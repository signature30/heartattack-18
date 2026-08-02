/** @odoo-module */

import { CashOpeningPopup } from "@point_of_sale/app/store/cash_opening_popup/cash_opening_popup";
import { patch } from "@web/core/utils/patch";
//import { useState } from "@odoo/owl";

patch(CashOpeningPopup.prototype, {
    //@override
    setup() {
        super.setup();
        this.state.openingCash = this.env.utils.formatCurrency(0, false);
    },

});
