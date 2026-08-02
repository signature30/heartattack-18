/** @odoo-module **/

import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

patch(TicketScreen.prototype, {

    _getSearchFields() {
        const fields = super._getSearchFields();


        // Add branch tracking number field
        fields.CALL_CENTER_CUSTOMER_NAME = {
            repr: (order) => order.customer_name ? String(order.customer_name) : "",
            displayName: _t("Call Center Customer"),
            modelField: "customer_name",
        };

        // Add daily branch tracking number field
        fields.CALL_CENTER_MOBILE = {
            repr: (order) => order.customer_mobile ? String(order.customer_mobile) : "",
            displayName: _t("Call Center Mobile"),
            modelField: "customer_mobile",
        };

        return fields;
    },
});
