/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { DeliveryOrderTypePopup } from "@signature_call_center/js/delivery_order_type_popup";

export class DeliveryOrderTypeButton extends Component {
    static template = "signature_call_center.DeliveryOrderTypeButton";

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
    }

    get isVisible() {
        return this.pos.config.is_call_center;
    }

    async onClick() {
        const order = this.pos.get_order();
        if (!order) {
            return;
        }

        const preselectedType = order.delivery_order_type || "home_delivery";

        const result = await makeAwaitable(this.dialog, DeliveryOrderTypePopup, {
            title: _t("Delivery Order Type"),
            preselectedType,
        });

        if (result && result.orderType) {
            order.delivery_order_type = result.orderType;
            const message =
                result.orderType === "pickup"
                    ? _t("Order type set to Pickup.")
                    : _t("Order type set to Home Delivery.");
            this.notification.add(message, { type: "success" });
        }
    }
}

