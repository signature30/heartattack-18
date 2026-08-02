/** @odoo-module **/

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

patch(PosStore.prototype, {
    async pay() {
        const order = this.get_order && this.get_order();
        if (
            this.config &&
            this.config.allow_pos_order_type &&
            this.config.pos_order_type_mandatory
        ) {
            const orderType = order && order.pos_order_type;
            if (!orderType) {
                this.dialog.add(AlertDialog, {
                    title: _t("Missing Order Type"),
                    body: _t("Please select an order type before proceeding to payment."),
                });
                return;
            }
        }
        return super.pay(...arguments);
    },
});

