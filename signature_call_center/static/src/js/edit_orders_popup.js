/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class EditOrdersPopup extends Component {
    static template = "signature_call_center.EditOrdersPopup";
    static components = { Dialog };
    static props = {
        title: String,
        orders: Array,
        close: Function,
        getPayload: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({
            selectedOrderId: null,
            searchTerm: ""
        });
    }

    get filteredOrders() {
        const searchTerm = this.state.searchTerm.toLowerCase();
        if (!searchTerm) {
            return this.props.orders;
        }

        return this.props.orders.filter(order => {
            const customerCallCenterName = (order.customer_call_center_name || "").toLowerCase();
            const customerCallCenterMobile = (order.customer_call_center_mobile || "").toLowerCase();
            const orderName = (order.name || "").toLowerCase();
            const note = (order.note || "").toLowerCase();

            return customerCallCenterName.includes(searchTerm) ||
                   customerCallCenterMobile.includes(searchTerm) ||
                   orderName.includes(searchTerm) ||
                   note.includes(searchTerm);
        });
    }

    updateSearch(ev) {
        this.state.searchTerm = ev.target.value;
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

    getTimeElapsed(dateString) {
        if (!dateString) return 'N/A';

        try {
            // Parse the date - handle both ISO format and other formats
            let orderDate;
            if (typeof dateString === 'string') {
                // If it's an ISO string, parse it correctly
                orderDate = new Date(dateString);
            } else {
                orderDate = new Date(dateString);
            }

            // Check if date is valid
            if (isNaN(orderDate.getTime())) {
                return 'N/A';
            }

            const now = new Date();
            const diffMs = now - orderDate;

            // If time is negative (future date), something is wrong
            if (diffMs < 0) {
                return 'Just now';
            }

            // Calculate time differences
            const diffMins = Math.floor(diffMs / 60000);
            const diffHours = Math.floor(diffMs / 3600000);
            const diffDays = Math.floor(diffMs / 86400000);

            // Return appropriate format
            if (diffMins < 1) {
                return 'Just now';
            } else if (diffMins < 60) {
                return `${diffMins} min ago`;
            } else if (diffHours < 24) {
                const hours = diffHours;
                return `${hours} ${hours === 1 ? 'hour' : 'hours'} ago`;
            } else {
                const days = diffDays;
                return `${days} ${days === 1 ? 'day' : 'days'} ago`;
            }
        } catch (error) {
            console.error('Error parsing date:', error, dateString);
            return 'N/A';
        }
    }
}
