/** @odoo-module **/

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { ask } from "@point_of_sale/app/store/make_awaitable_dialog";
import { _t } from "@web/core/l10n/translation";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";


patch(PosStore.prototype, {
    /**
     * Defensive override of showScreen to prevent crash when props is undefined.
     * Odoo 18 added a guard: if (name === "PaymentScreen" && !props.orderUuid)
     * which crashes if props is undefined (not passed as argument).
     */
    showScreen(name, props = {}) {
        return super.showScreen(name, props);
    },

    /**
     * Override payment button to skip lot/serial validation for transferred orders
     */
    async pay() {
        const currentOrder = this.get_order();

        // Check if this is a transferred order
        const isTransferredOrder = currentOrder && currentOrder.transferred_order_id;

        // Enforce channel selection when POS config has allow_channel enabled
        if (this.config && this.config.allow_channel) {
            const selectedChannel =
                currentOrder &&
                (currentOrder.selected_channel_id ||
                    (currentOrder.get_channel && currentOrder.get_channel()));
            if (!selectedChannel) {
                this.dialog.add(AlertDialog, {
                    title: _t("Missing Channel"),
                    body: _t("Please select a channel before proceeding to payment."),
                });
                return;
            }
        }


        // If it's a transferred order, skip lot/serial validation
        if (isTransferredOrder) {

            // Directly show payment screen without validation
            this.mobile_pane = "right";
            this.env.services.pos.showScreen("PaymentScreen", {
                orderUuid: this.selectedOrderUuid,
            });
            return;
        }

        // For non-transferred orders, use the standard validation
        return super.pay(...arguments);
    },
});

