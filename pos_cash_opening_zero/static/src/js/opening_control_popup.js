/* @odoo-modules */

import { patch } from "@web/core/utils/patch";
import { OpeningControlPopup } from "@point_of_sale/app/store/opening_control_popup/opening_control_popup";

patch(OpeningControlPopup.prototype, {
    /**
     * @override
     */
    setup() {
        super.setup();
        this.state.openingCash = this.env.utils.formatCurrency(0, false);
    },
    handleInputChange() {
        return;
    },
});
