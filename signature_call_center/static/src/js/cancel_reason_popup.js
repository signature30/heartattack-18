/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class CancelReasonPopup extends Component {
    static template = "signature_call_center.CancelReasonPopup";
    static components = { Dialog };
    static props = {
        title: { type: String, optional: true },
        orderName: String,
        close: Function,
        getPayload: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({ reason: '' });
    }

    confirm() {
        if (!this.state.reason.trim()) {
            return;
        }
        if (this.props.getPayload) {
            this.props.getPayload({ confirmed: true, reason: this.state.reason.trim() });
        }
        this.props.close();
    }

    cancel() {
        if (this.props.getPayload) {
            this.props.getPayload({ confirmed: false, reason: '' });
        }
        this.props.close();
    }
}
