/** @odoo-module */

import { CashierName } from "@point_of_sale/app/navbar/cashier_name/cashier_name";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(CashierName, {
    template: "search_pos_cashier_name.CashierName",
});

patch(CashierName.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
    },
    get cssClass() {
        return {};
    },
    onClick() {
        if (this.pos && this.pos.showScreen) {
            this.pos.showScreen("LoginScreen");
        }
    },
});
