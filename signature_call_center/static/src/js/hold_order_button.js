/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

export class HoldOrderButton extends Component {
    static template = "signature_call_center.HoldOrderButton";

    setup() {
        this.pos = usePos();
        this.notification = useService("notification");
    }

    get isVisible() {
        return this.pos.config.is_call_center;
    }

    async onClick() {
        const order = this.pos.get_order();
        if (!order) return;

        if (!order.delivery_order_type) {
            this.notification.add(_t("Please choose delivery order type first."), { type: "danger" });
            return;
        }

        if (!order.lines || order.lines.length === 0) {
            this.notification.add(_t("Please add products to the order before holding."), { type: "danger" });
            return;
        }

        if (!order.selected_customer_id || !order.selected_customer_data) {
            this.notification.add(_t("Please select a customer before holding the order."), { type: "danger" });
            return;
        }

        const customerData = order.selected_customer_data;
        const routeIndex = order.selected_route_index || 1;

        const parentLines = order.lines.filter(line => !line.combo_parent_id);
        const orderData = {
            lines: parentLines.map(line => ({
                product_id: line.product_id.id,
                qty: line.qty,
                price_unit: line.price_unit,
                discount: line.discount,
                note: line.customer_note || line.note || '',
                is_combo_parent: line.combo_line_ids && line.combo_line_ids.length > 0,
                combo_line_ids: line.combo_line_ids ? line.combo_line_ids.map(comboLine => ({
                    product_id: comboLine.product_id.id,
                    qty: comboLine.qty,
                    price_unit: comboLine.price_unit,
                    discount: comboLine.discount || 0,
                    note: comboLine.customer_note || comboLine.note || '',
                })) : [],
            })),
            delivery_order_type: order.delivery_order_type,
            route_index: routeIndex,
            note: order.call_center_order_note || order.general_note || '',
            selected_mobile: order.selected_mobile || null,
        };

        try {
            const result = await this.pos.data.call(
                'pos.session',
                'hold_order',
                [this.pos.session.id, orderData, customerData]
            );

            if (result.success) {
                this.notification.add(_t("Order placed on hold."), { type: "success" });

                // Clear current order
                order.delivery_order_type = null;
                const linesToRemove = [...order.lines];
                for (const line of linesToRemove) {
                    order.removeOrderline(line);
                }
                delete order.selected_customer_id;
                delete order.selected_customer_data;
                delete order.selected_route_index;
                delete order.selected_mobile;
                delete order.cc_popup_customer_id;
                delete order.cc_popup_selected_route_index;
                delete order.cc_popup_selected_mobiles;
                delete order.original_customer_call_center_id;
            } else {
                this.notification.add(result.error || _t("Failed to hold order."), { type: "danger" });
            }
        } catch (error) {
            this.notification.add(error.message || _t("An error occurred."), { type: "danger" });
        }
    }
}
