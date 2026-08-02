
    import { PosOrder } from "@point_of_sale/app/models/pos_order";
    import { patch } from "@web/core/utils/patch";

    patch(PosOrder.prototype, {        
        serialize(options) {
            const json = super.serialize(options);
            json.pos_order_type = this.pos_order_type || null;
            return json;
        }
    });