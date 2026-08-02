import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    setup(_defaultObj, options) {
        super.setup(...arguments);
        // Initialize void_type field
        this.void_type = this.void_type || false;
    },

    export_as_JSON() {
        const json = super.export_as_JSON(...arguments);

        // Include void_type in the exported JSON if it's set
        if (this.void_type) {
            json.void_type = this.void_type;
            console.log('Long Void: Exporting void_type:', this.void_type, 'for order:', this.name);
        }

        return json;
    },

    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        this.void_type = json.void_type || false;
    }
});
