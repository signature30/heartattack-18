/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { EditOrdersPopup } from "@signature_call_center/js/edit_orders_popup";

export class EditOrdersButton extends Component {
    static template = "signature_call_center.EditOrdersButton";

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
    }

    get isVisible() {
        // Show only if POS is configured as call center
        return this.pos.config.is_call_center;
    }

    async onClick() {
        try {
            // Fetch editable transferred orders from backend
            const orders = await this.pos.data.call(
                'pos.session',
                'get_editable_transferred_orders',
                [this.pos.session.id]
            );

            if (!orders || orders.length === 0) {
                this.notification.add(_t("No editable orders found within the time window."), {
                    type: "info",
                });
                return;
            }

            // Show popup with editable orders
            const result = await makeAwaitable(this.dialog, EditOrdersPopup, {
                title: _t("Editable Transferred Orders"),
                orders: orders
            });

            if (result && result.orderId) {
                await this.loadOrderForEdit(result.orderId, orders);
            }
        } catch (error) {
            this.notification.add(error.message || _t("Failed to load editable orders."), {
                type: "danger",
            });
        }
    }

    async loadOrderForEdit(orderId, orders) {
        try {
            const orderData = orders.find(o => o.id === orderId);
            if (!orderData) {
                this.notification.add(_t("Order not found."), {
                    type: "danger",
                });
                return;
            }

            // Get or create new order
            const currentOrder = this.pos.get_order();

            // Clear current order lines
            if (currentOrder) {
                const linesToRemove = [...currentOrder.lines];
                for (const line of linesToRemove) {
                    currentOrder.removeOrderline(line);
                }
            }

            // Load partner if exists
            if (orderData.partner_id) {
                const partner = this.pos.models["res.partner"].get(orderData.partner_id);
                if (partner) {
                    currentOrder.set_partner(partner);
                }
            }

            // Add order lines
            for (const lineData of orderData.lines) {
                const product = this.pos.models["product.product"].get(lineData.product_id);
                if (product) {
                    // Add line to current order
                    await this.pos.addLineToCurrentOrder(
                        {
                            product_id: product,
                            qty: lineData.qty,
                            price_unit: lineData.price_unit,
                            discount: lineData.discount || 0
                        },
                        {}
                    );

                    // Get the last added line to set customer note
                    const line = currentOrder.get_last_orderline();
                    if (line) {
                        line.customer_note = lineData.note || '';
                        if (lineData.discount) {
                            line.set_discount(lineData.discount);
                        }
                        if (lineData.price_unit) {
                            line.set_unit_price(lineData.price_unit);
                        }
                    }

                    // Handle combo lines if any
                    if (lineData.combo_line_ids && lineData.combo_line_ids.length > 0) {
                        for (const comboLineData of lineData.combo_line_ids) {
                            const comboProduct = this.pos.models["product.product"].get(comboLineData.product_id);
                            if (comboProduct) {
                                await this.pos.addLineToCurrentOrder(
                                    {
                                        product_id: comboProduct,
                                        qty: comboLineData.qty,
                                        price_unit: comboLineData.price_unit,
                                        discount: comboLineData.discount || 0
                                    },
                                    {}
                                );

                                const comboLine = currentOrder.get_last_orderline();
                                if (comboLine) {
                                    comboLine.customer_note = comboLineData.note || '';
                                    if (comboLineData.discount) {
                                        comboLine.set_discount(comboLineData.discount);
                                    }
                                    if (comboLineData.price_unit) {
                                        comboLine.set_unit_price(comboLineData.price_unit);
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Store the transferred order ID and customer info for re-transfer
            // Use DIRECT assignment because update() tries to resolve Many2one fields through ORM
            currentOrder.transferred_order_id = orderId;
            currentOrder.customer_call_center_id = orderData.customer_call_center_id;
            currentOrder.source_pos_config_id = orderData.source_pos_config_id;
            currentOrder.is_editing_transferred = true;
            currentOrder.original_customer_call_center_id = orderData.customer_call_center_id;
            currentOrder.delivery_order_type = orderData.delivery_order_type || null;

            if (orderData.customer_call_center_id) {
                const customer = this.pos.db.customer_call_centers.find(
                    (c) => c.id === orderData.customer_call_center_id
                );
                if (customer) {
                    currentOrder.selected_customer_id = customer.id;
                    currentOrder.selected_customer_data = customer;
                    currentOrder.selected_route_index = currentOrder.selected_route_index || 1;
                    // Restore previously selected mobile(s) from stored transfer data
                    if (orderData.customer_mobile || orderData.customer_mobile2) {
                        const restoredMobiles = [];
                        if (orderData.customer_mobile) restoredMobiles.push(orderData.customer_mobile);
                        if (orderData.customer_mobile2) restoredMobiles.push(orderData.customer_mobile2);
                        currentOrder.cc_popup_selected_mobiles = restoredMobiles;
                        currentOrder.selected_mobile = restoredMobiles.join(' / ');
                    } else if (orderData.customer_call_center_mobile) {
                        const mobiles = orderData.customer_call_center_mobile.split(', ').filter(m => m.trim());
                        currentOrder.cc_popup_selected_mobiles = mobiles;
                        currentOrder.selected_mobile = orderData.customer_call_center_mobile;
                    } else {
                        currentOrder.selected_mobile = customer.mobile || customer.mobile2 || null;
                        currentOrder.cc_popup_selected_mobiles = currentOrder.selected_mobile ? [currentOrder.selected_mobile] : [];
                    }
                    // Restore previously selected route from transferred order data if available
                    try {
                        const transfer = await this.pos.data.read(
                            "pos.transferred.order",
                            [orderId],
                            ["order_data"]
                        );
                        if (transfer && transfer.length && transfer[0].order_data) {
                            const parsed = JSON.parse(transfer[0].order_data);
                            if (parsed && parsed.route_index) {
                                currentOrder.selected_route_index = parsed.route_index;
                            }
                        }
                    } catch (e) {
                    }
                }
            }


            this.notification.add(_t("Order loaded successfully. Make your changes and transfer again."), {
                type: "success",
            });

        } catch (error) {
            console.error("Error loading order for edit:", error);
            this.notification.add(error.message || _t("Failed to load order."), {
                type: "danger",
            });
        }
    }
}
