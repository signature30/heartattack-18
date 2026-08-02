/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";

export class TrackOrdersButton extends Component {
    static template = "signature_call_center.TrackOrdersButton";

    setup() {
        this.pos = usePos();
    }

    get isVisible() {
        // Only visible on call center POS
        return this.pos.config.is_call_center;
    }

    onClick() {
        // Navigate to tracking screen
        this.pos.showScreen('TrackOrdersScreen');
    }
}
