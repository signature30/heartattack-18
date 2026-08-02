/** @odoo-module */

import { Navbar } from "@point_of_sale/app/navbar/navbar";
import { patch } from "@web/core/utils/patch";

patch(Navbar.prototype, {
    /**
     * Refresh hidden products from the server
     */
    async refreshHiddenProducts() {
        await this.pos.refreshHiddenProducts();
    },
});
