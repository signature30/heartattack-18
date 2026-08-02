/** @odoo-module **/

import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";

// Patch Order model to include call center fields in serialization (Odoo 18 uses serialize())
patch(PosOrder.prototype, {

    serialize(options = {}) {
        const data = super.serialize(...arguments);

        // Include call center fields that may be set directly on the order object
        // (not loaded from DB, so not automatically in the schema)
        if (this.transferred_order_id !== undefined) {
            data.transferred_order_id = this.transferred_order_id || false;
        }
        if (this.customer_call_center_id !== undefined) {
            data.customer_call_center_id = this.customer_call_center_id || false;
        }
        if (this.source_pos_config_id !== undefined) {
            data.source_pos_config_id = this.source_pos_config_id || false;
        }
        if (this.delivery_order_type !== undefined) {
            data.delivery_order_type = this.delivery_order_type || '';
        }
        data.payment_method = this.payment_method || 'cash';

        return data;
    },
});

// PaymentScreen patch removed - delivery_balance refresh functionality removed
