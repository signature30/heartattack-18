/** @odoo-module **/

import { PartnerLine } from "@point_of_sale/app/screens/partner_list/partner_line/partner_line";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(PartnerLine.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
    },

    get deliveryBalance() {
        const partner = this.props.partner;
        if (!partner) {
            return 0;
        }

        // Handle parent company relationship
        if (partner.parent_name) {
            const parent = this.pos.models["res.partner"].find((p) => p.name === partner.parent_name);
            if (parent) {
                return parent.delivery_balance || 0;
            }
        }

        return partner.delivery_balance || 0;
    },
});
