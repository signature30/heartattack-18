/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { _t } from "@web/core/l10n/translation";

export class ReceivedOrdersButton extends Component {
    static template = "signature_call_center.ReceivedOrdersButton";

    setup() {
        this.pos = usePos();
    }

    get isVisible() {
        // Show button for all POS (not just call centers)
        return true;
    }

    async onClick() {
        // Navigate to dedicated Transferred Orders screen
        this.pos.showScreen('TransferredOrdersScreen');
    }
}
