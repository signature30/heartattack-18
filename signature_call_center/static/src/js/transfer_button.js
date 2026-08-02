/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { CustomerCallCenterPopup } from "@signature_call_center/js/customer_call_center_popup";

export class TransferButton extends Component {
    static template = "signature_call_center.TransferButton";

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
    }

    get isVisible() {
        // Show only if POS is configured as call center
        return this.pos.config.is_call_center;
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

        // NEW: Check if customer already selected via SelectCustomerButton
        if (order.selected_customer_id && order.selected_customer_data) {
            // Customer already selected - proceed directly to transfer
            const customerId = order.selected_customer_id;
            const routeIndex = order.selected_route_index || 1;
            const orderNote = ''; // Can enhance later to store note separately
            const selectedMobiles = order.cc_popup_selected_mobiles || [];
            const paymentMethod = order.cc_popup_payment_method || 'cash';

            await this.transferOrder(customerId, orderNote, routeIndex, selectedMobiles, paymentMethod);
            return;
        }

        // No customer selected yet - show popup (backward compatibility)
        const preselectedCustomerId = order?.original_customer_call_center_id;

        // Show customer selection popup
        const popupProps = {
            title: _t("Select Customer for Transfer"),
            customers: this.pos.db.customer_call_centers || [],
            deliveryOrderType: order.delivery_order_type || '',
        };

        // Only add preselectedCustomerId if it's a valid number
        if (preselectedCustomerId && typeof preselectedCustomerId === 'number') {
            popupProps.preselectedCustomerId = preselectedCustomerId;
        }

        const result = await makeAwaitable(this.dialog, CustomerCallCenterPopup, popupProps);
        console.log('[PAYMENT_METHOD_DEBUG] popup result=', result);
        if (result && result.customerId) {
            console.log('[PAYMENT_METHOD_DEBUG] result.paymentMethod=', result.paymentMethod);
            // Apply the target POS pricelist to update order prices before transfer
            await this.pos.applyTargetPosPricelistForCustomer(
                result.customerId,
                result.routeIndex || 1,
                order.delivery_order_type
            );
            await this.transferOrder(result.customerId, result.orderNote || '', result.routeIndex, result.selectedMobiles || [], result.paymentMethod || 'cash');
        }
    }
    
    async transferOrder(customerId, orderNote, routeIndex, selectedMobiles = [], paymentMethod = null) {
        const order = this.pos.get_order();
        if (!order || order.lines.length === 0) {
            this.notification.add(_t("Please add products to the order before transferring."), {
                type: "danger",
            });
            return;
        }

        if (!order.delivery_order_type) {
            this.notification.add(_t("Please choose delivery order type"), {
                type: "danger",
            });
            return;
        }

        // Check if this is a re-transfer of an edited order
        const oldTransferredOrderId = order.transferred_order_id || null;

        const globalNote = order.call_center_order_note || order.general_note || '';
        if (globalNote && Array.isArray(order.lines)) {
            for (const line of order.lines) {
                if (line.customer_note === globalNote) {
                    line.customer_note = '';
                }
                if (line.note === globalNote) {
                    line.note = '';
                }
            }
        }

        const parentLines = order.lines.filter(line => !line.combo_parent_id);

        const orderData = {
            lines: parentLines.map(line => {
                return {
                    product_id: line.product_id.id,
                    qty: line.qty,
                    price_unit: line.price_unit,
                    discount: line.discount,
                    note: line.customer_note || line.note || '',
                    is_combo_parent: line.combo_line_ids && line.combo_line_ids.length > 0,
                    combo_line_ids: line.combo_line_ids ? line.combo_line_ids.map(comboLine => ({
                        product_id: comboLine.product_id.id,
                        qty: comboLine.qty,
                        price_unit: comboLine.price_unit,
                        discount: comboLine.discount || 0,
                        note: comboLine.customer_note || comboLine.note || ''
                    })) : []
                };
            }),
            partner_id: order.partner_id?.id || false,
            note: orderNote || '',
            delivery_order_type: order.delivery_order_type,
            route_index: routeIndex || 1,
            selected_mobiles: selectedMobiles || [],
            selected_mobile: selectedMobiles && selectedMobiles.length > 0 ? selectedMobiles[0] : '',
            payment_method: paymentMethod || order.cc_popup_payment_method || 'cash',
        };
        try {
            const result = await this.pos.transferOrderToPos(customerId, orderData, oldTransferredOrderId, routeIndex || 1);
            if (result.success) {
                this.notification.add(_t("Order has been transferred successfully."), {
                    type: "success",
                });

                order.delivery_order_type = null;

                const linesToRemove = [...order.lines];
                for (const line of linesToRemove) {
                    order.removeOrderline(line);
                }

                delete order.selected_customer_id;
                delete order.selected_customer_data;
                delete order.selected_route_index;
                delete order.selected_mobile;
                delete order.cc_popup_customer_id;
                delete order.cc_popup_selected_route_index;
                delete order.cc_popup_selected_mobiles;
                delete order.original_customer_call_center_id;

                delete order.transferred_order_id;
                delete order.is_editing_transferred;
                delete order.cc_popup_payment_method;

                // Clear target-POS hidden products so the next order starts fresh
                order.targetPosHiddenProductIds = new Set();
            } else {
                this.notification.add(result.error || _t("Unable to transfer order."), {
                    type: "danger",
                });
            }
        } catch (error) {
            this.notification.add(error.message || _t("An error occurred during transfer."), {
                type: "danger",
            });
        }
    }
}
