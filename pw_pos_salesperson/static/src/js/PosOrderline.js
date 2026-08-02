/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { PosOrder } from "@point_of_sale/app/models/pos_order";


// Load salespersons into PosStore
patch(PosStore.prototype, {
    async _processData(loadedData) {
        await super._processData(...arguments);
        this.sales_persons_by_id = loadedData['sales_persons_by_id'] || {};
    },
    
});

// Auto-assign salesperson when adding product
patch(ProductScreen.prototype, {
    addProductToOrder(line, opts) {
        const result = super.addProductToOrder(line, opts);
        const order = this.currentOrder;
        if(!order.config_id.allow_salesperson) return result; 
        const sol = order.get_selected_orderline();
        if (sol && sol.salesperson_id) return result;
        const cashier = this.pos.get_cashier();
        if (!cashier) return result;
        const allowed = this.pos.config.sale_person_ids || [];
        const salesperson = allowed.find(sp => sp.id === cashier.id);
        if (!salesperson) return result;
        sol.set_line_salesperson(salesperson);
        return result;
    },
});

// Patch PosOrderline MODEL (data)
patch(PosOrderline.prototype, {
    setup() {
        super.setup?.(...arguments);
        if (this.salesperson_id === undefined) {
            this.salesperson_id = null;
        }
    },

    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        if (json.salesperson_id) {
            const salesperson = this.get_salesperson_by_id(json.salesperson_id);
            if (salesperson) {
                this.set_line_salesperson(salesperson);
            }
        }
    },

    set_line_salesperson(salesperson) {
        this.salesperson_id = salesperson && salesperson.id ? salesperson : null;
        this.order?.notify('change');
    },

    get_line_salesperson() {
        if (this.salesperson_id && this.salesperson_id.id !== undefined) {
            return this.salesperson_id;
        }
        return null;
    },

    get_line_salesperson_name() {
        return this.salesperson_id?.name || null;
    },

    get_salesperson_image_url() {
        if (this.salesperson_id && this.salesperson_id.id !== undefined) {
            return this.salesperson_id.image_url || `/web/image?model=hr.employee&id=${this.salesperson_id.id}&field=avatar_128`;
        }
        return null;
    },

    remove_line_salesperson() {
        this.salesperson_id = null;
        this.order?.notify('change');
    },

    getDisplayData() {
        const baseData = super.getDisplayData?.() || {};
        return {
            ...baseData,
            salesperson_name: this.salesperson_id?.name || "",
            salesperson_name_image_url: this.get_salesperson_image_url() || "",
            salesperson_id: this.salesperson_id?.id || false,
        };
    },

    export_as_JSON() {
        const json = super.export_as_JSON(...arguments);
        if (this.salesperson_id && this.salesperson_id.id) {
            json.salesperson_id = this.salesperson_id.id;
        }
        return json;
    },

    delete() {
        // Clear salesperson_id before deletion to prevent disconnect issues
        this.salesperson_id = false;
        return super.delete?.(...arguments);
    },

    get_salesperson_by_id(salesperson_id) {
        return this.pos.sales_persons_by_id[salesperson_id];
    },
});

// Patch Orderline COMPONENT props
patch(Orderline, {
    props: {
        ...Orderline.props,
        line: {
            ...Orderline.props.line,
            shape: {
                ...Orderline.props.line.shape,
                salesperson_name: { type: String, optional: true },
                salesperson_name_image_url: { type: String, optional: true}, 
                salesperson_id: { type: [Number, Boolean], optional: true},
            },
        },
    },
});

// Patch PosOrder
patch(PosOrder.prototype, {
    removeSalesperson(line) {
        line.remove_line_salesperson?.();
    },

    setSalesperson(line) {
        this.triggerSalespersonUpdate(line);
    },

    triggerSalespersonUpdate(line) {
        console.log("Triggering salesperson update for line:", line);
    },
});