/** @odoo-module **/

import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

// Patch TicketScreen to add branch tracking number search fields and remove receipt/order number
patch(TicketScreen.prototype, {
    /**
     * Override to add branch_tracking_number and daily_branch_tracking_number as searchable fields
     * and remove RECEIPT_NUMBER and TRACKING_NUMBER fields
     */
    _getSearchFields() {
        const fields = super._getSearchFields();

        // Remove Receipt Number and Order Number from search
        delete fields.RECEIPT_NUMBER;
        delete fields.TRACKING_NUMBER;

        // Add branch tracking number field
        fields.BRANCH_TRACKING_NUMBER = {
            repr: (order) => order.branch_tracking_number ? String(order.branch_tracking_number) : "",
            displayName: _t("Branch Tracking #"),
            modelField: "branch_tracking_number",
        };

        // Add daily branch tracking number field
        fields.DAILY_BRANCH_TRACKING_NUMBER = {
            repr: (order) => order.daily_branch_tracking_number ? String(order.daily_branch_tracking_number) : "",
            displayName: _t("Daily Tracking #"),
            modelField: "daily_branch_tracking_number",
        };

        return fields;
    },
});
