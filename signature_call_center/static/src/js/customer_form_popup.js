/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class CustomerFormPopup extends Component {
    static template = "signature_call_center.CustomerFormPopup";
    static components = { Dialog };
    static props = {
        title: String,
        customer: { type: Object, optional: true },
        areas: Array,
        close: Function,
        getPayload: { type: Function, optional: true },
    };

    setup() {
        const extractId = (field) => {
            if (!field) return false;
            if (Array.isArray(field)) return field[0];
            if (typeof field === 'number') return field;
            return false;
        };

        this.state = useState({
            customer_name: this.props.customer?.customer_name || '',
            mobile: this.props.customer?.mobile || '',
            mobile2: this.props.customer?.mobile2 || '',
            address: this.props.customer?.address || '',
            address2: this.props.customer?.address2 || '',
            area_id: extractId(this.props.customer?.area_id),
            area2_id: extractId(this.props.customer?.area2_id),
            note: this.props.customer?.note || '',
        });
    }

    get isValid() {
        return this.state.customer_name && this.state.mobile && this.state.address;
    }
    

    async confirm() {
        if (!this.isValid) {
            return;
        }

        const customerData = {
            customer_name: this.state.customer_name,
            mobile: this.state.mobile,
            mobile2: this.state.mobile2,
            address: this.state.address,
            address2: this.state.address2,
            area_id: this.state.area_id || false,
            area2_id: this.state.area2_id || false,
            note: this.state.note,
        };

        if (this.props.getPayload) {
            this.props.getPayload({ customerData, customerId: this.props.customer?.id });
        }
        this.props.close();
    }

    cancel() {
        this.props.close();
    }
}
