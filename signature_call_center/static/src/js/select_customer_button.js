/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { CustomerCallCenterPopup } from "@signature_call_center/js/customer_call_center_popup";

export class SelectCustomerButton extends Component {
    static template = "signature_call_center.SelectCustomerButton";

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
    }

    get isVisible() {
        return this.pos.config.is_call_center;
    }

    get buttonLabel() {
        const order = this.pos.get_order();
        if (
            order &&
            order.lines &&
            order.lines.length > 0 &&
            order.selected_customer_id &&
            order.selected_customer_data
        ) {
            return order.selected_customer_data.customer_name || _t("Change Customer");
        }
        return _t("Select Customer");
    }

    get buttonIcon() {
        const order = this.pos.get_order();
        if (order && order.lines && order.lines.length > 0 && order.selected_customer_id) {
            return "fa-user-check";
        }
        return "fa-user-plus";
    }

    get customerDetails() {
        const order = this.pos.get_order();
        if (!order || !order.lines || order.lines.length === 0 || !order.selected_customer_data) {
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
            mobile: order.selected_mobile || customer.mobile || '',
            address: address,
            area: area,
        };
    }

    async onClick() {
        const order = this.pos.get_order();
        if (!order) {
            return;
        }

        if (!order.delivery_order_type) {
            this.notification.add(_t("Please choose delivery order type"), {
                type: "danger",
            });
            return;
        }

        const hasLines = order.lines && order.lines.length > 0;
        const preselectedCustomerId = hasLines
            ? order.selected_customer_id || order.original_customer_call_center_id
            : null;

        const popupProps = {
            title: order.selected_customer_id
                ? _t("Change Customer")
                : _t("Select Customer"),
            customers: this.pos.db.customer_call_centers || [],
            deliveryOrderType: order.delivery_order_type || '',
            confirmButtonText: _t("Select Customer"),
        };

        if (preselectedCustomerId && typeof preselectedCustomerId === 'number') {
            popupProps.preselectedCustomerId = preselectedCustomerId;
            // Also pass the previously selected route and mobile
            if (order.selected_route_index) {
                popupProps.preselectedRouteIndex = order.selected_route_index;
            }
            if (order.selected_mobile) {
                popupProps.preselectedMobile = order.selected_mobile;
            }
        }
        // Provide stored route index directly on order for popup to read
        order.cc_popup_selected_route_index = order.selected_route_index || null;

        const result = await makeAwaitable(this.dialog, CustomerCallCenterPopup, popupProps);

        if (result && result.customerId) {
            const customer = this.pos.db.customer_call_centers.find(c => c.id === result.customerId);

            if (customer) {
                order.selected_customer_id = result.customerId;
                order.selected_customer_data = customer;
                order.selected_route_index = result.routeIndex || 1;
                order.selected_mobile = result.selectedMobile || customer.mobile || null;
                order.original_customer_call_center_id = result.customerId;
                order.cc_popup_payment_method = result.paymentMethod || 'cash';
                order.payment_method = result.paymentMethod || 'cash';

                // Apply the target POS pricelist to update order prices
                await this.pos.applyTargetPosPricelistForCustomer(
                    result.customerId,
                    result.routeIndex || 1,
                    order.delivery_order_type
                );

                // Fetch hidden products for the target branch and store on order
                await this.pos.updateHiddenProductsForCustomer(
                    result.customerId,
                    result.routeIndex || 1,
                    order.delivery_order_type
                );

                this.notification.add(
                    _t("Customer %s selected", customer.customer_name),
                    { type: "success" }
                );
            }
        }
    }
}
