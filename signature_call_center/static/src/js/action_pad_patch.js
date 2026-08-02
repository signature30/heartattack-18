/** @odoo-module **/

import { ActionpadWidget } from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";
import { SelectedCustomerDisplay } from "@signature_call_center/js/selected_customer_display";
import { patch } from "@web/core/utils/patch";

// Patch ActionpadWidget to register SelectedCustomerDisplay component
patch(ActionpadWidget, {
    components: {
        ...ActionpadWidget.components,
        SelectedCustomerDisplay,
    },
});
