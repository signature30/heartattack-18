import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async setup() {
        await super.setup(...arguments);
        try {
            const [config] = await this.data.call(
                "pos.config",
                "read",
                [[this.config.id], ["allow_pos_order_type", "pos_default_order_type_id"]]
            );
            
            if (config.allow_pos_order_type && config.pos_default_order_type_id) {
                this.defaultOrderTypeId = config.pos_default_order_type_id[0];
                this.defaultOrderTypeName = config.pos_default_order_type_id[1];
            }
        } catch (error) {
            console.error("Error loading default order type:", error);
        }
    },
    
    add_new_order() {
        const order = super.add_new_order();
        if (this.defaultOrderTypeId && !order.pos_order_type) {
            order.pos_order_type = this.defaultOrderTypeId;
            order.pos_order_type_name = this.defaultOrderTypeName;
        }
        
        return order;
    }
});
