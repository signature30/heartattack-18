/** @odoo-module **/

import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { patch } from "@web/core/utils/patch";

patch(PosOrderline.prototype, {
    setup(vals) {
        super.setup(...arguments);
        // Mark if this is a delivery fee line
        this.is_delivery_fee = vals.is_delivery_fee || this.is_delivery_fee || false;
        // Mark if this is a transferred order line (to lock prices)
        this.is_transferred_line = vals.is_transferred_line || this.is_transferred_line || false;
        // Preserve salesperson_id from transferred orders
        if (vals.salesperson_id !== undefined) {
            this.salesperson_id = vals.salesperson_id;
        }
    },

    update(vals) {
        if (vals.is_delivery_fee !== undefined) {
            this.is_delivery_fee = vals.is_delivery_fee;
        }
        if (vals.is_transferred_line !== undefined) {
            this.is_transferred_line = vals.is_transferred_line;
        }
        if (vals.salesperson_id !== undefined) {
            this.salesperson_id = vals.salesperson_id;
        }
        return super.update(...arguments);
    },

    // Override to prevent price changes for transferred lines
    updatePrice(product, price_from_pricelist = false) {
        if (this.is_transferred_line) {
            return;
        }
        return super.updatePrice(...arguments);
    },

    // Override set_unit_price to prevent manual price changes on transferred lines
    set_unit_price(price) {
        if (this.is_transferred_line) {
            return;
        }
        return super.set_unit_price(...arguments);
    },

    export_as_JSON() {
        const json = super.export_as_JSON(...arguments);
        json.is_delivery_fee = this.is_delivery_fee;
        json.is_transferred_line = this.is_transferred_line;
        // Include salesperson_id for transfer to receiving POS
        // Extract ID from Many2one field (could be object with .id or just the ID number)
        if (this.salesperson_id) {
            json.salesperson_id = typeof this.salesperson_id === 'object' && this.salesperson_id.id
                ? this.salesperson_id.id
                : this.salesperson_id;
        }
        return json;
    },

    serialize() {
        const data = super.serialize(...arguments);
        data.is_delivery_fee = this.is_delivery_fee;
        data.is_transferred_line = this.is_transferred_line;
        // Include salesperson_id for transfer to receiving POS
        // Extract ID from Many2one field (could be object with .id or just the ID number)
        if (this.salesperson_id) {
            data.salesperson_id = typeof this.salesperson_id === 'object' && this.salesperson_id.id
                ? this.salesperson_id.id
                : this.salesperson_id;
        }
        return data;
    },

    // Override get_salesperson_by_id to support multiple lookup sources
    // This fixes the issue where salesperson is cleared when order is reloaded from backend
    get_salesperson_by_id(salesperson_id) {
        // First try: Check sales_persons_by_id (standard for pw_pos_salesperson)
        if (this.pos.sales_persons_by_id && this.pos.sales_persons_by_id[salesperson_id]) {
            return this.pos.sales_persons_by_id[salesperson_id];
        }

        // Second try: Check pos.config.sale_person_ids (available on all POS)
        if (this.pos.config.sale_person_ids && this.pos.config.sale_person_ids.length > 0) {
            const salesperson = this.pos.config.sale_person_ids.find(sp => sp.id === salesperson_id);
            if (salesperson) {
                return salesperson;
            }
        }

//        // Third try: Check hr.employee model (fallback)
        const employee = this.pos.models["hr.employee"]?.get(salesperson_id);
        if (employee) {
            return employee;
        }

        // Not found
        return null;
    },
});
