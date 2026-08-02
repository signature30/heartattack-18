/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";

export class DeliveryOrderTypePopup extends Component {
    static template = "signature_call_center.DeliveryOrderTypePopup";
    static components = { Dialog };
    static props = {
        title: String,
        close: Function,
        getPayload: { type: Function, optional: true },
        preselectedType: { type: String, optional: true },
    };

    setup() {
        this.state = useState({
            selectedType: this.props.preselectedType || "home_delivery",
        });
    }

    selectType(type) {
        this.state.selectedType = type;
    }

    confirm() {
        if (this.props.getPayload) {
            this.props.getPayload({ orderType: this.state.selectedType });
        }
        this.props.close();
    }

    cancel() {
        this.props.close();
    }
}

