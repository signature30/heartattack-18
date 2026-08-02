/** @odoo-module **/

import { Orderline } from "@point_of_sale/app/store/models";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

// ----------------- Orderline Patch -----------------
patch(Orderline.prototype, "pw_pos_salesperson.OrderlinePatch", {
    // init_from_JSON(json) {
    //     super.init_from_JSON(...arguments);
    //     if (json.salesperson_id) {
    //         const salesperson = this.get_salesperson_by_id(json.salesperson_id);
    //         if (salesperson) {
    //             this.set_line_salesperson(salesperson);
    //         }
    //     }
    // },

    set_line_salesperson(salesperson) {
        this.salesperson_id = salesperson && salesperson.id ? salesperson : null;
    },

    get_line_salesperson() {
        if (this.salesperson_id && this.salesperson_id.id !== undefined) {
            return this.salesperson_id;
        }
        return null;
    },

    get_salesperson_image_url() {
        if (this.salesperson_id && this.salesperson_id.id !== undefined) {
            return `${window.location.origin}/web/image?model=hr.employee&field=image_128&id=${this.salesperson_id.id}`;
        }
        return null;
    },

    remove_sale_person() {
        this.salesperson_id = null;
    },

    // export_as_JSON() {
    //     const json = super.export_as_JSON(...arguments);
    //     if (this.salesperson_id) {
    //         json.salesperson_id = this.salesperson_id.id;
    //     }
    //     return json;
    // },

    get_salesperson_by_id(salesperson_id) {
        return this.pos.sales_persons_by_id[salesperson_id];
    },
});

// ----------------- PosStore Patch -----------------
patch(PosStore.prototype, "pw_pos_salesperson.PosStorePatch", {
    async _processData(loadedData) {
        await super._processData(...arguments);
        this.sales_persons_by_id = loadedData['sales_persons_by_id'] || {};
    }
});
