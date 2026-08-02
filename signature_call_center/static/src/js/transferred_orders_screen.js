/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { registry } from "@web/core/registry";

export class TransferredOrdersScreen extends Component {
    static template = "signature_call_center.TransferredOrdersScreen";

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");

        this.state = useState({
            transferredOrders: [],
            selectedOrderId: null,
            isLoading: true,
        });

        this.loadTransferredOrders();
    }

    async loadTransferredOrders() {
        try {
            this.state.isLoading = true;

            const transferredOrders = await this.pos.data.call(
                'pos.session',
                'get_received_orders',
                [this.pos.session.id]
            );


            this.state.transferredOrders = transferredOrders || [];
        } catch (error) {
            this.notification.add(_t("Failed to load transferred orders."), {
                type: "danger",
            });
            this.state.transferredOrders = [];
        } finally {
            this.state.isLoading = false;
        }
    }

    selectOrder(orderId) {
        this.state.selectedOrderId = orderId;
    }

    isSelected(orderId) {
        return this.state.selectedOrderId === orderId;
    }

    getOrderTotal(order) {
        if (!order.lines) return 0;
        return order.lines.reduce((sum, line) => {
            const lineTotal = line.qty * line.price_unit * (1 - (line.discount || 0) / 100);
            return sum + lineTotal;
        }, 0);
    }

    formatCurrency(amount) {
        return this.env.utils.formatCurrency(amount);
    }

    async loadOrder() {
        if (!this.state.selectedOrderId) {
            this.notification.add(_t("Please select an order to load."), {
                type: "warning",
            });
            return;
        }

        try {
            const orderData = this.state.transferredOrders.find(
                o => o.id === this.state.selectedOrderId
            );

            if (!orderData) {
                this.dialog.add(AlertDialog, {
                    title: _t("Error"),
                    body: _t("Transferred order not found."),
                });
                return;
            }


            // Create new order in current POS
            const order = this.pos.add_new_order();

            // Set general note first
            if (orderData.note) {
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
                        note: line.note || '',
                        price_type: 'original',
                        is_transferred_line: true,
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
                                    note: comboLine.note || '',
                                    combo_parent_id: orderLine,
                                    price_type: 'original',
                                    is_transferred_line: true,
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

            // Add Delivery Line
            if (orderData.delivery_product_id) {
                let deliveryProduct = this.pos.models["product.product"].get(orderData.delivery_product_id);

                // If product not in cache, fetch it and create a minimal record
                if (!deliveryProduct) {
                    try {
                        // Read basic product info
                        const productData = await this.pos.data.read(
                            'product.product',
                            [orderData.delivery_product_id],
                            ['id', 'display_name', 'lst_price', 'categ_id', 'uom_id', 'taxes_id', 'pos_categ_ids']
                        );

                        if (productData && productData.length > 0) {
                            const product = productData[0];

                            // Create minimal product object for order line
                            deliveryProduct = {
                                id: product.id,
                                display_name: product.display_name || 'Delivery Service',
                                lst_price: product.lst_price || 0,
                                categ_id: Array.isArray(product.categ_id) ? product.categ_id : [product.categ_id || 1, ''],
                                uom_id: Array.isArray(product.uom_id) ? product.uom_id : [product.uom_id || 1, ''],
                                taxes_id: product.taxes_id || [],
                                pos_categ_ids: Array.isArray(product.pos_categ_ids) ? product.pos_categ_ids : [],
                                type: 'service',
                                available_in_pos: true,
                            };
                        }
                    } catch (error) {
                        console.error('[MANUAL] Failed to fetch delivery product:', error);
                    }
                }

                if (deliveryProduct) {
                    const exists = order.lines.some(l => l.product_id.id === orderData.delivery_product_id);
                    if (!exists) {
                        this.pos.models["pos.order.line"].create({
                            order_id: order,
                            product_id: deliveryProduct,
                            qty: 1,
                            price_unit: orderData.delivery_fees || 0,
                            price_type: 'original',
                            is_delivery_fee: true,
                        });
                    }
                } else {
                    console.warn('[MANUAL] Delivery product not found:', orderData.delivery_product_id);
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
            // Use DIRECT assignment because update() tries to resolve Many2one fields through ORM
            order.transferred_order_id = this.state.selectedOrderId;
            order.customer_call_center_id = orderData.customer_call_center_id;
            order.source_pos_config_id = orderData.source_pos_config_id;

            // Store customer fields from call center
            order.customer_name = orderData.customer_name || '';
            order.customer_address = orderData.customer_address || '';
            order.customer_mobile = orderData.customer_mobile || '';
            order.customer_mobile2 = orderData.customer_mobile2 || '';
            order.customer_area_id = orderData.customer_area_id || false;
            order.customer_pos_config_id = orderData.customer_pos_config_id || false;
            order.delivery_order_type = orderData.delivery_order_type || '';



            // Mark the transferred order as received and link to this POS order
            await this.pos.data.call(
                'pos.session',
                'mark_order_as_received',
                [this.state.selectedOrderId]
            );

            // Remove from list
            this.state.transferredOrders = this.state.transferredOrders.filter(
                o => o.id !== this.state.selectedOrderId
            );
            this.state.selectedOrderId = null;

            // Navigate to product screen
            this.pos.showScreen('ProductScreen');

            this.notification.add(_t("Order loaded successfully."), {
                type: "success",
            });

        } catch (error) {
            console.error("Failed to load transferred order:", error);
            this.dialog.add(AlertDialog, {
                title: _t("Error"),
                body: error.message || _t("Failed to load transferred order."),
            });
        }
    }

    async refresh() {
        await this.loadTransferredOrders();
        this.notification.add(_t("Orders refreshed."), {
            type: "success",
        });
    }

    close() {
        this.pos.showScreen('ProductScreen');
    }
}

registry.category("pos_screens").add("TransferredOrdersScreen", TransferredOrdersScreen);
