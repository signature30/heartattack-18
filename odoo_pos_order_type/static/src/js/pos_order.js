
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    setup(vals) {
        super.setup(...arguments);
        if (vals.pos_order_type) {
            this.pos_order_type = vals.pos_order_type;
        } else if (!this.pos_order_type && this.config) {
            if (
                this.config.allow_pos_order_type &&
                this.config.pos_default_order_type_id
            ) {
                this.pos_order_type = this.config.pos_default_order_type_id.id;
            }
        }
    },

    serialize() {
        const data = super.serialize(...arguments);
        data.pos_order_type = this.pos_order_type || false;  
        return data;
    },
    
    export_for_printing(baseUrl, headerData) {
        const result = super.export_for_printing(...arguments);
        result.pos_order_type = this.pos_order_type;
        result.pos_order_type_name = this.pos_order_type_name
        // result.pos_order_type_type = this.pos_order_type_type
        return result;
    }
});