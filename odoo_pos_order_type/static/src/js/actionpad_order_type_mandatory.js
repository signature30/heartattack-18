/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ActionpadWidget } from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

patch(ActionpadWidget.prototype, {
    async submitOrder() {
        const order = this.pos.get_order && this.pos.get_order();
        if (
            this.pos.config &&
            this.pos.config.allow_pos_order_type &&
            this.pos.config.pos_order_type_mandatory
        ) {
            const orderType = order && order.pos_order_type;
            if (!orderType) {
                const dialogService =
                    (this.env && this.env.services && this.env.services.dialog) ||
                    this.dialog;
                if (dialogService) {
                    dialogService.add(AlertDialog, {
                        title: _t("Missing Order Type"),
                        body: _t("Please select an order type before submitting the order."),
                    });
                }
                return;
            }
        }
        return super.submitOrder(...arguments);
    },
});

