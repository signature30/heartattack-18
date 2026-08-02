/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { OrderTypePopup } from "./OrderTypePopup";

patch(ControlButtons.prototype, {
    async onClickAddOrderType() {
        const order = this.pos.get_order();
        if(typeof(order) === 'object'){
            this.dialog.add(OrderTypePopup, {
                title: _t("Add Ordert Type"),
                getPayload: async (type) => {
                    if (type && type.id) {
                        order.pos_order_type = parseInt(type.id);
                    }
                }
            });
        }
    }
});