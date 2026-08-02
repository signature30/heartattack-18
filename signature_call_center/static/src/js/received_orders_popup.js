/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class ReceivedOrdersPopup extends Component {
    static template = "signature_call_center.ReceivedOrdersPopup";
    static components = { Dialog };
    static props = {
        title: String,
        orders: Array,
        close: Function,
        getPayload: { type: Function, optional: true },
    };
    
    setup() {
        this.state = useState({
            selectedOrderId: null
        });
    }
    
    selectOrder(orderId) {
        this.state.selectedOrderId = orderId;
    }
    
    isSelected(orderId) {
        return this.state.selectedOrderId === orderId;
    }
    
    confirm() {
        if (this.state.selectedOrderId) {
            if (this.props.getPayload) {
                this.props.getPayload({ orderId: this.state.selectedOrderId });
            }
            this.props.close();
        }
    }

    cancel() {
        this.props.close();
    }
    
    formatDate(dateString) {
        if (!dateString) return '';
        const date = new Date(dateString);
        return date.toLocaleString();
    }
    
    calculateTotal(order) {
        if (!order.lines) return '0.00';
        const total = order.lines.reduce((sum, line) => {
            const lineTotal = line.qty * line.price_unit * (1 - (line.discount || 0) / 100);
            return sum + lineTotal;
        }, 0);
        return total.toFixed(2);
    }
}
