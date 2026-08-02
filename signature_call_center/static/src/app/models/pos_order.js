/** @odoo-module **/

import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";


// Patch PosOrder to add transferred_order_id field
patch(PosOrder.prototype, {
    setup(_defaultObj, options) {
        super.setup(...arguments);
        // Initialize transferred_order_id field
        this.transferred_order_id = this.transferred_order_id || false;
        this.customer_call_center_id = this.customer_call_center_id || false;
        this.source_pos_config_id = this.source_pos_config_id || false;
                // Initialize customer fields from call center
        this.customer_name = this.customer_name || '';
        this.customer_address = this.customer_address || '';
        this.customer_mobile = this.customer_mobile || '';
        this.customer_mobile2 = this.customer_mobile2 || '';
        this.customer_area_id = this.customer_area_id || false;
        this.customer_pos_config_id = this.customer_pos_config_id || false;

        // Customer selected early via SelectCustomerButton
        this.selected_customer_id = this.selected_customer_id || null;
        this.selected_customer_data = this.selected_customer_data || null;
        this.selected_route_index = this.selected_route_index || 1;
        this.selected_mobile = this.selected_mobile || null;
    },

    serialize() {
        const data = super.serialize(...arguments);

        // Always export transferred_order_id field (even if false)
        data.transferred_order_id = this.transferred_order_id || false;
        data.customer_call_center_id = this.customer_call_center_id || false;
        data.source_pos_config_id = this.source_pos_config_id || false;

        // Export customer fields from call center
        data.customer_name = this.customer_name || '';
        data.customer_address = this.customer_address || '';
        data.customer_mobile = this.customer_mobile || '';
        data.customer_mobile2 = this.customer_mobile2 || '';
        data.customer_area_id = this.customer_area_id || false;
        data.customer_pos_config_id = this.customer_pos_config_id || false;

        // NOTE: selected_customer_* fields are frontend-only temporary fields
        // used for the transfer workflow. They should NOT be serialized to backend.
        // These fields are only stored in memory for UI display and are consumed
        // by the transfer function. Regular POS orders don't need these fields.

        return data;
    },

    // Note: setup() is used for initialization in Odoo 18, not init_from_JSON
    // The setup() method above handles initialization of these fields
});
