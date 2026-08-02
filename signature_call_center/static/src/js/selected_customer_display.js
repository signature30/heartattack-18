/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";

export class SelectedCustomerDisplay extends Component {
    static template = "signature_call_center.SelectedCustomerDisplay";

    setup() {
        this.pos = usePos();
    }

    get isVisible() {
        // Customer info is now integrated into the SelectCustomerButton
        // No need to show separate banner
        return false;
    }

    get customerData() {
        const order = this.pos.get_order();
        if (!order || !order.selected_customer_data) {
            return null;
        }

        const customer = order.selected_customer_data;
        const routeIndex = order.selected_route_index || 1;

        let address = '';
        let area = '';

        if (routeIndex === 2) {
            address = customer.address2 || '';
            area = customer.area2_name || '';
        } else {
            address = customer.address || '';
            area = customer.area_name || '';
        }

        return {
            name: customer.customer_name || '',
            mobile: order.selected_mobile || customer.mobile || '',
            address: address,
            area: area,
            deliveryType: order.delivery_order_type || ''
        };
    }
}
