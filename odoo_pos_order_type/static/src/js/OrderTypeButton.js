/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
// import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { OrderTypePopup } from "./OrderTypePopup";

patch(ControlButtons.prototype, {

    async onClickAddOrderType() {
        var order = this.pos.get_order();
        if(typeof(order) === 'object'){
            this.dialog.add(OrderTypePopup, {
                title: _t("Choose Ordert Type"),
                getPayload: async (type) => {
                    if (type && type !== "") {
                        order.pos_order_type = type.id;
                        order.pos_order_type_name = type.name;
                    }
                }
            });
        }
    },
    get typeName() {
        const name = this.pos.get_order()?.pos_order_type_name;
        return name ? ' ' + name: _t(' Order Type');
    }
});