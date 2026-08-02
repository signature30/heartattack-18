/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { _t } from "@web/core/l10n/translation";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

patch(TicketScreen.prototype, {
    setup() {
        super.setup();

        // Initialize transferred orders cache
        this._transferredOrdersCache = [];

        // Load transferred orders if starting with TRANSFERRED filter
        if (this.state.filter === 'TRANSFERRED') {
            this.loadTransferredOrders();
        }
    },

    //@override
//    _getFilterOptions() {
//        const options = super._getFilterOptions();
//
//        // Add TRANSFERRED filter option
//        options.set('TRANSFERRED', {
//            text: _t('Transferred Orders'),
//        });
//
//        return options;
//    },

    //@override
    async onFilterSelected(selectedFilter) {
        await super.onFilterSelected(selectedFilter);

        // Load transferred orders when TRANSFERRED filter is selected
        if (selectedFilter === 'TRANSFERRED') {
            await this.loadTransferredOrders();
        }
    },

    async loadTransferredOrders() {
        try {

            // Get transferred orders from backend
            const transferredOrders = await this.pos.data.call(
                'pos.session',
                'get_received_orders',
                [this.pos.session.id]
            );


            // Store in a cache for display
            this._transferredOrdersCache = (transferredOrders || []).map(order => ({
                id: `transferred_${order.id}`,
                uuid: `transferred_${order.id}`,
                name: order.name,
                partner_id: order.partner_id,
                partner_name: order.partner_name || '',
                date_order: order.date_order,
                lines: order.lines || [],
                note: order.note || '',
                state: 'draft',
                is_transferred: true,
                transferred_order_id: order.id,
                finalized: false,
                uiState: { displayed: true },
                get_orderlines: () => [],
                get_partner: () => null,
                get_partner_name: () => order.partner_name || '',
                get_total_with_tax: () => this.calculateTransferredOrderTotal(order),
                get_screen_data: () => ({ name: 'TRANSFERRED' }),
                getFloatingOrderName: () => order.name,
                get_cardholder_name: () => '',
                employee_id: null,
                payment_ids: [],
            }));
        } catch (error) {
            console.error("Failed to load transferred orders:", error);
            this._transferredOrdersCache = [];
        }
    },

    calculateTransferredOrderTotal(orderData) {
        if (!orderData.lines) return 0;
        return orderData.lines.reduce((sum, line) => {
            const lineTotal = line.qty * line.price_unit * (1 - (line.discount || 0) / 100);
            return sum + lineTotal;
        }, 0);
    },

    //@override
    getFilteredOrderList() {
        if (this.state.filter === 'TRANSFERRED') {
            // Return cached transferred orders directly
            return this._transferredOrdersCache || [];
        }

        return super.getFilteredOrderList();
    },

    //@override
    onClickOrder(order) {
        // For already-synced orders, just load them normally
        // The transferred order loading is handled by auto_receive_service
        super.onClickOrder(order);
    },

    async loadTransferredOrderIntoPos(orderInfo) {
        try {
            // Get full order details
            const transferredOrders = await this.pos.data.call(
                'pos.session',
                'get_received_orders',
                [this.pos.session.id]
            );

            const orderData = transferredOrders.find(o => o.id === orderInfo.transferred_order_id);

            if (!orderData) {
                this.dialog.add(AlertDialog, {
                    title: _t("Error"),
                    body: _t("Transferred order not found."),
                });
                return;
            }


            // Create new order in current POS
            const order = this.pos.add_new_order();

            // Set order note FIRST before adding products (for reactivity)
            if (orderData.note) {

                // Use the correct field name: general_note
                order.update({ general_note: orderData.note });

            }

            // Add products from transferred order
            for (const line of orderData.lines || []) {
                const product = this.pos.models["product.product"].get(line.product_id);
                if (product) {

                    // Create order line directly using the model
                    const orderLine = this.pos.models["pos.order.line"].create({
                        order_id: order,
                        product_id: product,
                        qty: line.qty,
                        price_unit: line.price_unit,
                        discount: line.discount || 0,
                        customer_note: line.note || '',
                        note: line.note || '', // Try both fields
                        price_type: 'original',
                    });


                    // Handle combo products
                    if (line.is_combo_parent && line.combo_line_ids && line.combo_line_ids.length > 0) {
                        const comboLines = [];
                        for (const comboLine of line.combo_line_ids) {
                            const comboProduct = this.pos.models["product.product"].get(comboLine.product_id);
                            if (comboProduct) {
                                const comboOrderLine = this.pos.models["pos.order.line"].create({
                                    order_id: order,
                                    product_id: comboProduct,
                                    qty: comboLine.qty,
                                    price_unit: comboLine.price_unit,
                                    discount: comboLine.discount || 0,
                                    customer_note: comboLine.note || '',
                                    combo_parent_id: orderLine,
                                    price_type: 'original',
                                });
                                comboLines.push(comboOrderLine);
                            }
                        }
                        if (comboLines.length > 0) {
                            orderLine.update({ combo_line_ids: [['link', ...comboLines]] });
                        }
                    }
                }
            }

            // Set partner if exists
            if (orderData.partner_id) {
                const partner = this.pos.models["res.partner"].get(orderData.partner_id);
                if (partner) {
                    order.update({ partner_id: partner });
                }
            }


            // Store the transferred order ID on the order for later reference
            order.transferred_order_id = orderInfo.transferred_order_id;

            // Navigate to product screen
            this.pos.showScreen('ProductScreen');

        } catch (error) {
            console.error("Failed to load transferred order:", error);
            this.dialog.add(AlertDialog, {
                title: _t("Error"),
                body: error.message || _t("Failed to load transferred order."),
            });
        }
    },
});
