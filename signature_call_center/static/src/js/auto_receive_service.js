/** @odoo-module **/

import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

/**
 * Service to automatically receive and process transferred orders
 */
export const autoReceiveService = {
    dependencies: ["pos", "notification"],

    async start(env, { pos, notification }) {
        let isPolling = false;
        let pollingInterval = null;
        let lastCheckedTime = new Date();
        // Track processed order IDs to prevent duplicates
        const processedOrderIds = new Set();
        // Track cancelled orders that have already been notified
        const notifiedCancelledOrders = new Set();

        /**
         * Check for cancelled transferred orders and remove them from POS
         */
        const checkForCancelledOrders = async () => {
            try {
                // Get all orders in the current POS that have transferred_order_id
                const allOrders = pos.models["pos.order"].getAll();
                const transferredOrdersInPos = allOrders.filter(o => o.transferred_order_id);

                if (transferredOrdersInPos.length === 0) {
                    return; // No transferred orders to check
                }

                // Get IDs of all transferred orders in POS
                const transferredOrderIds = transferredOrdersInPos.map(o => o.transferred_order_id);

                // Call backend to check which ones are cancelled
                const cancelledOrderIds = await pos.data.call(
                    'pos.session',
                    'get_cancelled_transferred_orders',
                    [transferredOrderIds]
                );

                if (!cancelledOrderIds || cancelledOrderIds.length === 0) {
                    return; // No cancelled orders
                }


                // Mark cancelled orders as 'cancel' state (for KDS tracking)
                for (const order of transferredOrdersInPos) {
                    if (cancelledOrderIds.includes(order.transferred_order_id)) {

                        // Update order state to 'cancel' instead of deleting
                        // This keeps the order visible in KDS but marked as cancelled
                        order.state = 'cancel';

                        // Remove from processed list so it can be auto-received again if needed
                        processedOrderIds.delete(order.transferred_order_id);

                        // Only show notification if we haven't notified about this cancelled order before
                        if (!notifiedCancelledOrders.has(order.transferred_order_id)) {
                            notification.add(
                                _t("Order %s was cancelled by call center", order.name),
                                { type: "warning" }
                            );
                            // Mark this cancelled order as notified
                            notifiedCancelledOrders.add(order.transferred_order_id);
                        }
                    }
                }

            } catch (error) {
                console.error('[AUTO-RECEIVE] Error checking for cancelled orders:', error);
            }
        };

        /**
         * Check for new transferred orders and automatically process them
         */
        const checkForNewOrders = async () => {
            // Skip if already processing or POS not ready
            if (isPolling || !pos.session || !pos.config) {
                return;
            }

            // Only check if auto-receive is enabled and not a call center
            if (!pos.config.auto_receive_orders || pos.config.is_call_center) {
                return;
            }

            try {
                isPolling = true;

                // Get pending transferred orders
                const transferredOrders = await pos.data.call(
                    'pos.session',
                    'get_received_orders',
                    [pos.session.id]
                );

                if (transferredOrders && transferredOrders.length > 0) {

                    // Process each order (skip already processed ones)
                    for (const orderData of transferredOrders) {
                        // Check if already processed in this session
                        if (processedOrderIds.has(orderData.id)) {
                            continue;
                        }

                        try {
                            await processTransferredOrder(orderData);
                            // Mark as processed
                            processedOrderIds.add(orderData.id);
                        } catch (error) {
                            notification.add(
                                _t("Failed to process transferred order %s: %s", orderData.name, error.message),
                                { type: "danger" }
                            );
                        }
                    }
                }

                // Check for cancelled orders and remove them
                await checkForCancelledOrders();

                lastCheckedTime = new Date();
            } catch (error) {
                console.error('[AUTO-RECEIVE] Error checking for orders:', error);
            } finally {
                isPolling = false;
            }
        };

        /**
         * Update an existing order with new data (for edited/re-transferred orders)
         */
        const updateExistingOrder = async (order, orderData) => {

            // Update general note if changed
            if (orderData.note !== order.general_note) {
                order.update({ general_note: orderData.note });
            }

            // Do NOT update partner - customer should always remain blank in receiving POS

            // Build a map of existing lines by product_id for quick lookup
            const existingLinesMap = new Map();
            for (const line of order.lines) {
                if (!line.combo_parent_id) { // Only track parent lines, not combo children
                    const key = line.product_id.id;
                    if (!existingLinesMap.has(key)) {
                        existingLinesMap.set(key, []);
                    }
                    existingLinesMap.get(key).push(line);
                }
            }

            // Build a map of new lines by product_id
            const newLinesMap = new Map();
            for (const lineData of orderData.lines || []) {
                const key = lineData.product_id;
                if (!newLinesMap.has(key)) {
                    newLinesMap.set(key, []);
                }
                newLinesMap.get(key).push(lineData);
            }

            // Track which existing lines we've matched
            const matchedExistingLines = new Set();

            // Process new lines: update existing or create new
            for (const lineData of orderData.lines || []) {
                const product = pos.models["product.product"].get(lineData.product_id);
                if (!product) {
                    console.warn('[AUTO-RECEIVE] Product not found:', lineData.product_id);
                    continue;
                }

                // Try to find a matching existing line
                const existingLines = existingLinesMap.get(lineData.product_id) || [];
                let matchedLine = null;

                for (const existingLine of existingLines) {
                    if (!matchedExistingLines.has(existingLine.uuid)) {
                        // Check if price and discount match (to handle multiple lines of same product)
                        if (Math.abs(existingLine.price_unit - lineData.price_unit) < 0.01 &&
                            (existingLine.discount || 0) === (lineData.discount || 0)) {
                            matchedLine = existingLine;
                            matchedExistingLines.add(existingLine.uuid);
                            break;
                        }
                    }
                }

                if (matchedLine) {
                    // Update existing line

                    // Update quantity (Odoo POS automatically handles showing cancellations/additions)
                    if (matchedLine.qty !== lineData.qty) {
                        matchedLine.set_quantity(lineData.qty);
                        // Mark as changed for kitchen preparation
                        if (!matchedLine.skip_change) {
                            matchedLine.setHasChange(true);
                        }
                    }

                    // Update customer note if changed
                    if (matchedLine.customer_note !== lineData.note) {
                        matchedLine.customer_note = lineData.note || '';
                        matchedLine.note = lineData.note || '';
                        // Mark as changed for kitchen preparation
                        if (!matchedLine.skip_change) {
                            matchedLine.setHasChange(true);
                        }
                    }

                    // Note: We don't update price or discount on existing lines to preserve kitchen flow
                } else {
                    // Add new line (product added in edit)

                    // Get salesperson object from ID if available
                    let salesperson = null;
                    if (lineData.salesperson_id) {
                        // First try: Look in pos.config.sale_person_ids (this is the standard list)
                        if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                            salesperson = pos.config.sale_person_ids.find(sp => sp.id === lineData.salesperson_id);
                        }
                        // Second try: sales_persons_by_id (if available)
                        if (!salesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[lineData.salesperson_id]) {
                            salesperson = pos.sales_persons_by_id[lineData.salesperson_id];
                        }
                        // Third try: hr.employee model
                        if (!salesperson) {
                            salesperson = pos.models["hr.employee"]?.get(lineData.salesperson_id);
                        }
                    }

                    const orderLine = pos.models["pos.order.line"].create({
                        order_id: order,
                        product_id: product,
                        qty: lineData.qty,
                        price_unit: lineData.price_unit,
                        discount: lineData.discount || 0,
                        customer_note: lineData.note || '',
                        note: lineData.note || '',
                        price_type: 'original',
                        is_transferred_line: true,
                        salesperson_id: salesperson || null,  // Pass salesperson directly in create
                    });

                    // Explicitly set salesperson using the proper method to ensure UI update
                    if (salesperson && typeof salesperson === 'object') {
                        orderLine.set_line_salesperson(salesperson);
                    }

                    // IMPORTANT: Set saved_quantity to 0 so kitchen sees this as a new item
                    orderLine.saved_quantity = 0;
                    orderLine.setHasChange(true);
                    matchedExistingLines.add(orderLine.uuid);

                    // Handle combo products
                    if (lineData.is_combo_parent && lineData.combo_line_ids && lineData.combo_line_ids.length > 0) {
                        const comboLines = [];
                        for (const comboLine of lineData.combo_line_ids) {
                            const comboProduct = pos.models["product.product"].get(comboLine.product_id);
                            if (comboProduct) {
                                // Get salesperson for combo line (use combo's salesperson or parent's)
                                let comboSalesperson = null;
                                const comboSalespersonId = comboLine.salesperson_id || lineData.salesperson_id;
                                if (comboSalespersonId) {
                                    // First try: pos.config.sale_person_ids
                                    if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                                        comboSalesperson = pos.config.sale_person_ids.find(sp => sp.id === comboSalespersonId);
                                    }
                                    // Second try: sales_persons_by_id
                                    if (!comboSalesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[comboSalespersonId]) {
                                        comboSalesperson = pos.sales_persons_by_id[comboSalespersonId];
                                    }
                                    // Third try: hr.employee model
                                    if (!comboSalesperson) {
                                        comboSalesperson = pos.models["hr.employee"]?.get(comboSalespersonId);
                                    }
                                }

                                const comboOrderLine = pos.models["pos.order.line"].create({
                                    order_id: order,
                                    product_id: comboProduct,
                                    qty: comboLine.qty,
                                    price_unit: comboLine.price_unit,
                                    discount: comboLine.discount || 0,
                                    customer_note: comboLine.note || '',
                                    note: comboLine.note || '',
                                    combo_parent_id: orderLine,
                                    price_type: 'original',
                                    is_transferred_line: true,
                                    salesperson_id: comboSalesperson || null,  // Pass salesperson directly in create
                                });

                                // Explicitly set salesperson using the proper method to ensure UI update
                                if (comboSalesperson && typeof comboSalesperson === 'object') {
                                    comboOrderLine.set_line_salesperson(comboSalesperson);
                                }

                                // IMPORTANT: Set saved_quantity to 0 for combo lines too
                                comboOrderLine.saved_quantity = 0;
                                comboOrderLine.setHasChange(true);
                                matchedExistingLines.add(comboOrderLine.uuid);
                                comboLines.push(comboOrderLine);
                            }
                        }
                        if (comboLines.length > 0) {
                            orderLine.update({ combo_line_ids: [['link', ...comboLines]] });
                        }
                    }
                }
            }

            // Remove lines that are no longer in the new order (products removed in edit)
            // IMPORTANT: Don't remove delivery fee lines - they should be preserved
            const linesToRemove = [];
            for (const line of [...order.lines]) {
                if (!line.combo_parent_id && !matchedExistingLines.has(line.uuid) && !line.is_delivery_fee) {
                    linesToRemove.push(line);
                }
            }

            // Remove lines after iteration to avoid modifying array while iterating
            for (const line of linesToRemove) {
                // Set quantity to 0 to show cancellation in kitchen
                line.set_quantity(0);
                // Mark for preparation change
                if (!line.skip_change) {
                    line.setHasChange(true);
                }
            }

            // Set transferred_order_id DIRECTLY on the order object
            // Don't use update() because it tries to resolve Many2one fields through ORM
            order.transferred_order_id = orderData.id;
            order.customer_call_center_id = orderData.customer_call_center_id;
            order.source_pos_config_id = orderData.source_pos_config_id;
            // Set customer fields from call center
            order.customer_name = orderData.customer_name || '';
            order.customer_address = orderData.customer_address || '';
            order.customer_mobile = orderData.customer_mobile || '';
            order.customer_area_id = orderData.customer_area_id || false;
            order.customer_pos_config_id = orderData.customer_pos_config_id || false;
            order.delivery_order_type = orderData.delivery_order_type || '';
            order.payment_method = orderData.payment_method || 'cash';

        };

        /**
         * Process a single transferred order
         */
        const processTransferredOrder = async (orderData) => {

            // Check if this is a re-transfer (edit) of an existing order
            const isEdit = orderData.parent_transferred_order_id !== false && orderData.parent_transferred_order_id !== undefined;

            let order;

            if (isEdit) {
                // Find the existing order that was created from the parent transferred order

                // Debug: List all orders and their transferred_order_id
                const allOrders = pos.models["pos.order"].getAll();
                allOrders.forEach(o => {
                });

                order = pos.models["pos.order"].find(o => {
                    const match = o.transferred_order_id === orderData.parent_transferred_order_id;
                    if (match) {
                    }
                    return match;
                });

                if (order) {

                    // Update the existing order instead of creating a new one
                    await updateExistingOrder(order, orderData);
                    // Add Delivery Line if needed (for Edit)
                    if (orderData.delivery_product_id) {
                        let deliveryProduct = pos.models["product.product"].get(orderData.delivery_product_id);

                        // If product not in cache, fetch it using searchRead which adds to cache
                        if (!deliveryProduct) {
                            try {
                                // Use searchRead to fetch and automatically add to cache
                                const productData = await pos.data.searchRead(
                                    'product.product',
                                    [['id', '=', orderData.delivery_product_id]],
                                    ['display_name', 'lst_price', 'categ_id', 'uom_id', 'taxes_id', 'pos_categ_ids', 'available_in_pos', 'type']
                                );

                                if (productData && productData.length > 0) {
                                    // Now try to get it from cache again
                                    deliveryProduct = pos.models["product.product"].get(orderData.delivery_product_id);
                                }
                            } catch (error) {
                                console.error('[EDIT] Failed to fetch delivery product:', error);
                            }
                        }

                        if (deliveryProduct) {
                            // Find existing delivery line
                            const existingDeliveryLine = order.lines.find(l => l.is_delivery_fee);

                            if (existingDeliveryLine) {
                                // Update existing delivery line if price changed
                                if (existingDeliveryLine.price_unit !== (orderData.delivery_fees || 0)) {
                                    existingDeliveryLine.price_unit = orderData.delivery_fees || 0;
                                    existingDeliveryLine.setHasChange(true);
                                }
                                // Ensure quantity is 1
                                if (existingDeliveryLine.qty !== 1) {
                                    existingDeliveryLine.set_quantity(1);
                                    existingDeliveryLine.setHasChange(true);
                                }
                                // Update salesperson if needed (from first product line)
                                let deliverySalesperson = null;
                                const firstLine = orderData.lines && orderData.lines.length > 0 ? orderData.lines[0] : null;
                                if (firstLine && firstLine.salesperson_id) {
                                    // First try: Look in pos.config.sale_person_ids
                                    if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                                        deliverySalesperson = pos.config.sale_person_ids.find(sp => sp.id === firstLine.salesperson_id);
                                    }
                                    // Second try: sales_persons_by_id (if available)
                                    if (!deliverySalesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[firstLine.salesperson_id]) {
                                        deliverySalesperson = pos.sales_persons_by_id[firstLine.salesperson_id];
                                    }
                                    // Third try: hr.employee model
                                    if (!deliverySalesperson) {
                                        deliverySalesperson = pos.models["hr.employee"]?.get(firstLine.salesperson_id);
                                    }
                                }
                                // Update salesperson if it changed
                                if (deliverySalesperson) {
                                    if (existingDeliveryLine.salesperson_id !== deliverySalesperson) {
                                        existingDeliveryLine.set_line_salesperson(deliverySalesperson);
                                        existingDeliveryLine.setHasChange(true);
                                    }
                                }
                            } else {
                                // Create new delivery line
                                // Get salesperson from the first product line
                                let deliverySalesperson = null;
                                const firstLine = orderData.lines && orderData.lines.length > 0 ? orderData.lines[0] : null;
                                if (firstLine && firstLine.salesperson_id) {
                                    // First try: Look in pos.config.sale_person_ids
                                    if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                                        deliverySalesperson = pos.config.sale_person_ids.find(sp => sp.id === firstLine.salesperson_id);
                                    }
                                    // Second try: sales_persons_by_id (if available)
                                    if (!deliverySalesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[firstLine.salesperson_id]) {
                                        deliverySalesperson = pos.sales_persons_by_id[firstLine.salesperson_id];
                                    }
                                    // Third try: hr.employee model
                                    if (!deliverySalesperson) {
                                        deliverySalesperson = pos.models["hr.employee"]?.get(firstLine.salesperson_id);
                                    }
                                }

                                const dl = pos.models["pos.order.line"].create({
                                    order_id: order,
                                    product_id: deliveryProduct,
                                    qty: 1,
                                    price_unit: orderData.delivery_fees || 0,  // Use full delivery_fees (20 LE)
                                    price_type: 'original',
                                    is_delivery_fee: true,
                                    salesperson_id: deliverySalesperson || null,  // Assign salesperson from first product line
                                });

                                // Explicitly set salesperson using the proper method to ensure UI update
                                if (deliverySalesperson && typeof deliverySalesperson === 'object') {
                                    dl.set_line_salesperson(deliverySalesperson);
                                }

                                dl.setHasChange(true);
                            }
                        } else {
                            console.warn('[EDIT] Delivery product not found:', orderData.delivery_product_id);
                        }
                    }

                    // Update transferred_order_id to the new one so future polls match correctly
                    order.transferred_order_id = orderData.id;

                    // Mark the new transferred order as received
                    await pos.data.call(
                        'pos.session',
                        'mark_order_as_received',
                        [orderData.id]
                    );

                    // Send changes to preparation
                    if (pos.config.module_pos_restaurant && pos.orderPreparationCategories?.size) {
                        try {
                            order.lines.forEach(line => {
                                console.log(`  - ${line.product_id.display_name}: qty=${line.qty}, hasChange=${line.uiState.hasChange}`);
                            });

                            // Ensure this is the current order before sending to preparation
                            const currentOrder = pos.get_order();

                            if (currentOrder?.id !== order.id) {
                                pos.set_order(order);
                            }

                            // Send to preparation
                            await pos.sendOrderInPreparationUpdateLastChange(order);

                            // Add to pending orders (required for proper tracking)
                            if (pos.addPendingOrder) {
                                pos.addPendingOrder([order.id]);
                            }

                            notification.add(
                                _t("Order %s updated and sent to preparation", orderData.name),
                                { type: "success" }
                            );
                        } catch (error) {
                            console.error('[AUTO-RECEIVE] EDIT - Failed to send update to preparation:', error);
                            console.error('[AUTO-RECEIVE] EDIT - Error details:', error);
                            console.error('[AUTO-RECEIVE] EDIT - Error stack:', error.stack);
                            notification.add(
                                _t("Order %s updated but failed to send to preparation: %s", orderData.name, error.message),
                                { type: "warning" }
                            );
                        }
                    } else {

                        notification.add(
                            _t("Order %s updated successfully", orderData.name),
                            { type: "success" }
                        );
                    }

                    return;
                }
            }

            // Create new order in current POS (for new transfers or if existing order not found)
            order = pos.add_new_order();

            // IMPORTANT: Ensure this is the current selected order
            pos.set_order(order);

            // CRITICAL: Set transferred_order_id FIRST, before adding any lines
            // This ensures the field is set before any auto-sync happens
            order.transferred_order_id = orderData.id;
            order.customer_call_center_id = orderData.customer_call_center_id;
            order.source_pos_config_id = orderData.source_pos_config_id;
            // Set customer fields from call center
            order.customer_name = orderData.customer_name || '';
            order.customer_address = orderData.customer_address || '';
            order.customer_mobile = orderData.customer_mobile || '';
            order.customer_area_id = orderData.customer_area_id || false;
            order.customer_pos_config_id = orderData.customer_pos_config_id || false;
            order.delivery_order_type = orderData.delivery_order_type || '';
            order.payment_method = orderData.payment_method || 'cash';
            console.log('[PAYMENT_METHOD_DEBUG] new order: orderData.payment_method=', orderData.payment_method, '=> order.payment_method=', order.payment_method);

            // Set general note
            if (orderData.note) {
                order.update({ general_note: orderData.note });
            }

            // Add products from transferred order
            for (const line of orderData.lines || []) {
                const product = pos.models["product.product"].get(line.product_id);
                if (product) {
                    // Get salesperson object from ID if available
                    let salesperson = null;

                    if (line.salesperson_id) {
                        // First try: Look in pos.config.sale_person_ids (this is the standard list)
                        if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                            salesperson = pos.config.sale_person_ids.find(sp => sp.id === line.salesperson_id);

                        }

                        // Second try: sales_persons_by_id (if available)
                        if (!salesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[line.salesperson_id]) {
                            salesperson = pos.sales_persons_by_id[line.salesperson_id];
                        }

                        // Third try: hr.employee model
                        if (!salesperson) {
                            salesperson = pos.models["hr.employee"]?.get(line.salesperson_id);
                        }
                    }

                    // Create order line with salesperson_id included in initial creation
                    const orderLine = pos.models["pos.order.line"].create({
                        order_id: order,
                        product_id: product,
                        qty: line.qty,
                        price_unit: line.price_unit,
                        discount: line.discount || 0,
                        customer_note: line.note || '',
                        note: line.note || '',
                        price_type: 'original',
                        is_transferred_line: true,
                        salesperson_id: salesperson || null,  // Pass salesperson directly in create
                    });

                    // Explicitly set salesperson using the proper method to ensure UI update
                    if (salesperson && typeof salesperson === 'object') {
                        orderLine.set_line_salesperson(salesperson);
                        const displayData = orderLine.getDisplayData();
                    }

                    // IMPORTANT: Set saved_quantity to 0 so kitchen sees this as a new item
                    orderLine.saved_quantity = 0;
                    orderLine.setHasChange(true);

                    // Handle combo products
                    if (line.is_combo_parent && line.combo_line_ids && line.combo_line_ids.length > 0) {
                        const comboLines = [];
                        for (const comboLine of line.combo_line_ids) {
                            const comboProduct = pos.models["product.product"].get(comboLine.product_id);
                            if (comboProduct) {
                                // Get salesperson for combo line (use combo's salesperson or parent's)
                                let comboSalesperson = null;
                                const comboSalespersonId = comboLine.salesperson_id || line.salesperson_id;
                                if (comboSalespersonId) {
                                    // First try: pos.config.sale_person_ids
                                    if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                                        comboSalesperson = pos.config.sale_person_ids.find(sp => sp.id === comboSalespersonId);
                                    }
                                    // Second try: sales_persons_by_id
                                    if (!comboSalesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[comboSalespersonId]) {
                                        comboSalesperson = pos.sales_persons_by_id[comboSalespersonId];
                                    }
                                    // Third try: hr.employee model
                                    if (!comboSalesperson) {
                                        comboSalesperson = pos.models["hr.employee"]?.get(comboSalespersonId);
                                    }
                                }

                                const comboOrderLine = pos.models["pos.order.line"].create({
                                    order_id: order,
                                    product_id: comboProduct,
                                    qty: comboLine.qty,
                                    price_unit: comboLine.price_unit,
                                    discount: comboLine.discount || 0,
                                    customer_note: comboLine.note || '',
                                    note: comboLine.note || '',
                                    combo_parent_id: orderLine,
                                    price_type: 'original',
                                    is_transferred_line: true,
                                    salesperson_id: comboSalesperson || null,  // Pass salesperson directly in create
                                });

                                // Explicitly set salesperson using the proper method to ensure UI update
                                if (comboSalesperson && typeof comboSalesperson === 'object') {
                                    comboOrderLine.set_line_salesperson(comboSalesperson);
                                }

                                // IMPORTANT: Set saved_quantity to 0 for combo lines too
                                comboOrderLine.saved_quantity = 0;
                                comboOrderLine.setHasChange(true);
                                comboLines.push(comboOrderLine);
                            }
                        }
                        if (comboLines.length > 0) {
                            orderLine.update({ combo_line_ids: [['link', ...comboLines]] });
                        }
                    }
                }
            }

            // Add Delivery Line (for New Order)
            if (orderData.delivery_product_id) {
                let deliveryProduct = pos.models["product.product"].get(orderData.delivery_product_id);

                // If product not in cache, fetch it using searchRead which adds to cache
                if (!deliveryProduct) {
                    try {
                        // Use searchRead to fetch and automatically add to cache
                        const productData = await pos.data.searchRead(
                            'product.product',
                            [['id', '=', orderData.delivery_product_id]],
                            ['display_name', 'lst_price', 'categ_id', 'uom_id', 'taxes_id', 'pos_categ_ids', 'available_in_pos', 'type']
                        );

                        if (productData && productData.length > 0) {
                            // Now try to get it from cache again
                            deliveryProduct = pos.models["product.product"].get(orderData.delivery_product_id);
                        }
                    } catch (error) {
                        console.error('[NEW] Failed to fetch delivery product:', error);
                    }
                }

                if (deliveryProduct) {
                    // Check if already exists (should not for new order, but safe check)
                    const exists = order.lines.some(l => l.product_id.id === orderData.delivery_product_id);
                    if (!exists) {
                        // Get salesperson from the first product line (to assign to delivery line)
                        let deliverySalesperson = null;
                        const firstLine = orderData.lines && orderData.lines.length > 0 ? orderData.lines[0] : null;
                        if (firstLine && firstLine.salesperson_id) {
                            // First try: Look in pos.config.sale_person_ids
                            if (pos.config.sale_person_ids && pos.config.sale_person_ids.length > 0) {
                                deliverySalesperson = pos.config.sale_person_ids.find(sp => sp.id === firstLine.salesperson_id);
                            }
                            // Second try: sales_persons_by_id (if available)
                            if (!deliverySalesperson && pos.sales_persons_by_id && pos.sales_persons_by_id[firstLine.salesperson_id]) {
                                deliverySalesperson = pos.sales_persons_by_id[firstLine.salesperson_id];
                            }
                            // Third try: hr.employee model
                            if (!deliverySalesperson) {
                                deliverySalesperson = pos.models["hr.employee"]?.get(firstLine.salesperson_id);
                            }
                        }

                        const dl = pos.models["pos.order.line"].create({
                            order_id: order,
                            product_id: deliveryProduct,
                            qty: 1,
                            price_unit: orderData.delivery_fees || 0,  // Use full delivery_fees (20 LE)
                            price_type: 'original',
                            is_delivery_fee: true,
                            salesperson_id: deliverySalesperson || null,  // Assign salesperson from first product line
                        });

                        // Explicitly set salesperson using the proper method to ensure UI update
                        if (deliverySalesperson && typeof deliverySalesperson === 'object') {
                            dl.set_line_salesperson(deliverySalesperson);
                        }

                        dl.saved_quantity = 0;
                        dl.setHasChange(true);
                    }
                } else {
                    console.warn('[NEW] Delivery product not found:', orderData.delivery_product_id);
                }
            }

            // Do NOT set partner - customer should always remain blank in receiving POS

            // Mark the transferred order as received
            await pos.data.call(
                'pos.session',
                'mark_order_as_received',
                [orderData.id]
            );

            // Automatically send to preparation if this is a restaurant POS
            if (pos.config.module_pos_restaurant && pos.orderPreparationCategories?.size) {
                try {

                    // Ensure this is the current order
                    const currentOrder = pos.get_order();

                    if (currentOrder?.id !== order.id) {
                        pos.set_order(order);
                    }

                    // Send to preparation
                    await pos.sendOrderInPreparationUpdateLastChange(order);

                    // Add to pending orders (required for proper tracking)
                    if (pos.addPendingOrder) {
                        pos.addPendingOrder([order.id]);
                    }

                    // Only create new order if there isn't already another order
                    // This prevents creating unnecessary empty orders
                    const allOrders = pos.models["pos.order"].getAll();
                    if (allOrders.length === 1 && allOrders[0].id === order.id) {
                        pos.add_new_order();
                    }

                    notification.add(
                        _t("Order %s received and sent to preparation", orderData.name),
                        { type: "success" }
                    );
                } catch (error) {
                    notification.add(
                        _t("Order %s received but failed to send to preparation: %s", orderData.name, error.message),
                        { type: "warning" }
                    );
                }
            } else {
                if (!pos.config.module_pos_restaurant) {
                }
                if (!pos.orderPreparationCategories?.size) {
                }

                // Create a new empty order for non-restaurant POS
                pos.add_new_order();

                notification.add(
                    _t("Order %s received successfully", orderData.name),
                    { type: "success" }
                );
            }

        };

        /**
         * Start the polling service
         */
        const startPolling = () => {
            if (pollingInterval) {
                return; // Already running
            }

            const interval = (pos.config.order_check_interval || 30) * 1000;

            // Check immediately on start
            checkForNewOrders();

            // Then check periodically
            pollingInterval = setInterval(checkForNewOrders, interval);
        };

        /**
         * Stop the polling service
         */
        const stopPolling = () => {
            if (pollingInterval) {
                clearInterval(pollingInterval);
                pollingInterval = null;
            }
        };

        // Start polling when POS is ready
        if (pos.config && pos.config.auto_receive_orders && !pos.config.is_call_center) {
            startPolling();
        }

        return {
            checkForNewOrders,
            startPolling,
            stopPolling,
        };
    },
};

registry.category("services").add("auto_receive_orders", autoReceiveService);
