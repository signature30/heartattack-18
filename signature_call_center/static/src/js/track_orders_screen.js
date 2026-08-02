/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { CancelReasonPopup } from "@signature_call_center/js/cancel_reason_popup";
import { registry } from "@web/core/registry";

export class TrackOrdersScreen extends Component {
    static template = "signature_call_center.TrackOrdersScreen";
    static props = { "*": true };

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");

        this.state = useState({
            orders: [],
            selectedOrderId: null,
            isLoading: true,
            filterState: 'all',
            filterDeliveryType: 'all',
            searchTerm: '',
        });

        this.loadOrders();
    }

    async loadOrders() {
        try {
            this.state.isLoading = true;
            const orders = await this.pos.data.call(
                'pos.session',
                'get_tracked_transferred_orders',
                [this.pos.session.id]
            );
            this.state.orders = orders || [];
        } catch (error) {
            console.error('[TRACK ORDERS] Error loading orders:', error);
            this.notification.add(_t("Failed to load orders."), {
                type: "danger",
            });
            this.state.orders = [];
        } finally {
            this.state.isLoading = false;
        }
    }

    get filteredOrders() {
        let filtered = this.state.orders;

        // Apply delivery type filter
        if (this.state.filterDeliveryType !== 'all') {
            filtered = filtered.filter(o => o.delivery_order_type === this.state.filterDeliveryType);
        }

        // Apply state filter
        if (this.state.filterState !== 'all') {
            filtered = filtered.filter(o => o.state === this.state.filterState);
        }

        // Apply search filter
        const search = this.state.searchTerm.toLowerCase();
        if (search) {
            filtered = filtered.filter(o =>
                (o.name || '').toLowerCase().includes(search) ||
                (o.customer_name || '').toLowerCase().includes(search) ||
                (o.customer_mobile || '').toLowerCase().includes(search)
            );
        }

        return filtered;
    }

    deliveryTypeCount(type) {
        if (type === 'all') return this.state.orders.length;
        return this.state.orders.filter(o => o.delivery_order_type === type).length;
    }

    stateCount(state) {
        let base = this.state.filterDeliveryType === 'all'
            ? this.state.orders
            : this.state.orders.filter(o => o.delivery_order_type === this.state.filterDeliveryType);
        if (state === 'all') return base.length;
        return base.filter(o => o.state === state).length;
    }

    getDeliveryTypeLabel(type) {
        const labels = { pickup: _t('Pickup'), home_delivery: _t('Home Delivery') };
        return labels[type] || type;
    }

    setDeliveryTypeFilter(type) {
        this.state.filterDeliveryType = type;
        this.state.filterState = 'all';
    }

    selectOrder(orderId) {
        this.state.selectedOrderId = orderId;
    }

    isSelected(order) {
        return this.state.selectedOrderId === order.id;
    }

    getSelectedOrder() {
        if (!this.state.selectedOrderId) return null;
        return this.state.orders.find(o => o.id === this.state.selectedOrderId);
    }

    canRestoreOrder(order) {
        return order && order.state === 'hold';
    }

    async restoreOrder() {
        const order = this.getSelectedOrder();
        if (!order || order.state !== 'hold') return;

        try {
            const result = await this.pos.data.call(
                'pos.session',
                'restore_hold_order',
                [order.id, this.pos.session.id]
            );

            if (!result.success) {
                this.notification.add(result.error || _t("Failed to restore order."), { type: "danger" });
                return;
            }

            const { order_data, customer_call_center_id } = result;
            const currentOrder = this.pos.get_order();

            // Clear existing lines
            if (currentOrder.lines && currentOrder.lines.length > 0) {
                const linesToRemove = [...currentOrder.lines];
                for (const line of linesToRemove) {
                    currentOrder.removeOrderline(line);
                }
            }

            // Add lines from the held order
            for (const lineData of order_data.lines || []) {
                const product = this.pos.models["product.product"].get(lineData.product_id);
                if (!product) {
                    console.warn('[RESTORE] Product not found:', lineData.product_id);
                    continue;
                }

                const orderLine = this.pos.models["pos.order.line"].create({
                    order_id: currentOrder,
                    product_id: product,
                    qty: lineData.qty,
                    price_unit: lineData.price_unit,
                    discount: lineData.discount || 0,
                    customer_note: lineData.note || '',
                    note: lineData.note || '',
                    price_type: 'original',
                });

                // Handle combo products
                if (lineData.is_combo_parent && lineData.combo_line_ids && lineData.combo_line_ids.length > 0) {
                    const comboLines = [];
                    for (const comboLine of lineData.combo_line_ids) {
                        const comboProduct = this.pos.models["product.product"].get(comboLine.product_id);
                        if (comboProduct) {
                            const comboOrderLine = this.pos.models["pos.order.line"].create({
                                order_id: currentOrder,
                                product_id: comboProduct,
                                qty: comboLine.qty,
                                price_unit: comboLine.price_unit,
                                discount: comboLine.discount || 0,
                                customer_note: comboLine.note || '',
                                note: comboLine.note || '',
                                combo_parent_id: orderLine,
                                price_type: 'original',
                            });
                            comboLines.push(comboOrderLine);
                        }
                    }
                    if (comboLines.length > 0) {
                        orderLine.update({ combo_line_ids: [['link', ...comboLines]] });
                    }
                }
            }

            // Restore customer selection
            if (customer_call_center_id) {
                const customer = (this.pos.db.customer_call_centers || []).find(c => c.id === customer_call_center_id);
                if (customer) {
                    currentOrder.selected_customer_id = customer_call_center_id;
                    currentOrder.selected_customer_data = customer;
                    currentOrder.selected_route_index = order_data.route_index || 1;
                    currentOrder.original_customer_call_center_id = customer_call_center_id;
                    currentOrder.selected_mobile = order_data.selected_mobile || customer.mobile || null;
                }
            }

            // Restore delivery order type
            currentOrder.delivery_order_type = order_data.delivery_order_type || null;

            this.notification.add(_t("Order restored successfully."), { type: "success" });
            await this.loadOrders();
            this.state.selectedOrderId = null;
            this.pos.showScreen('ProductScreen');

        } catch (error) {
            console.error('[RESTORE] Error:', error);
            this.notification.add(error.message || _t("Failed to restore order."), { type: "danger" });
        }
    }

    canCancelOrder(order) {
        if (!order) {
            return false;
        }


        if (!['pending', 'received'].includes(order.state)) {
            return false;
        }

        const editTimeMinutes = this.pos.config.edit_time_minutes || 20;
        const orderDate = new Date(order.create_date);
        const now = new Date();
        const diffMins = Math.floor((now - orderDate) / 60000);

        return diffMins <= editTimeMinutes;
    }

    async cancelOrder() {
        const order = this.getSelectedOrder();
        if (!order) return;

        if (!this.canCancelOrder(order)) {
            this.notification.add(
                _t("This order cannot be cancelled."),
                { type: "warning" }
            );
            return;
        }

        // Cancel reason popup
        const cancelData = await makeAwaitable(this.dialog, CancelReasonPopup, {
            title: _t("Cancel Order"),
            orderName: order.name,
        });

        if (!cancelData || !cancelData.confirmed) return;

        try {
            const result = await this.pos.data.call(
                'pos.session',
                'cancel_transferred_order',
                [order.id, this.pos.session.id, cancelData.reason]
            );

            if (result.success) {
                this.notification.add(_t("Order cancelled successfully."), {
                    type: "success",
                });
                await this.loadOrders();
                this.state.selectedOrderId = null;
            } else {
                this.notification.add(result.error || _t("Failed to cancel order."), {
                    type: "danger",
                });
            }
        } catch (error) {
            console.error('[TRACK ORDERS] Cancel error:', error);
            this.notification.add(error.message || _t("Failed to cancel order."), {
                type: "danger",
            });
        }
    }

    setFilter(state) {
        this.state.filterState = state;
    }

    updateSearch(event) {
        this.state.searchTerm = event.target.value;
    }

    async refresh() {
        await this.loadOrders();
        this.notification.add(_t("Orders refreshed."), {
            type: "success",
        });
    }

    close() {
        this.pos.showScreen('ProductScreen');
    }

    getStateBadgeClass(state) {
        const badgeClasses = {
            'hold': 'badge-dark',
            'pending': 'badge-warning',
            'received': 'badge-info',
            'paid': 'badge-success',
            'cancelled': 'badge-secondary',
            'restored': 'badge-light border',
        };
        return badgeClasses[state] || 'badge-secondary';
    }

    getStateLabel(state) {
        const labels = {
            'hold': _t('On Hold'),
            'pending': _t('Pending'),
            'received': _t('Received'),
            'paid': _t('Paid'),
            'cancelled': _t('Cancelled'),
            'restored': _t('Restored'),
        };
        return labels[state] || state;
    }

    formatCurrency(amount) {
        return this.env.utils.formatCurrency(amount);
    }

    formatDate(dateString) {
        if (!dateString) return 'N/A';
        try {
            const date = new Date(dateString);
            if (isNaN(date.getTime())) return 'N/A';
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        } catch (e) {
            return 'N/A';
        }
    }

    getTimeElapsed(dateString) {
        if (!dateString) return 'N/A';

        try {
            const orderDate = new Date(dateString);
            if (isNaN(orderDate.getTime())) {
                return 'N/A';
            }

            const now = new Date();
            const diffMs = now - orderDate;

            if (diffMs < 0) {
                return 'Just now';
            }

            const diffMins = Math.floor(diffMs / 60000);
            const diffHours = Math.floor(diffMs / 3600000);
            const diffDays = Math.floor(diffMs / 86400000);

            if (diffMins < 1) {
                return 'Just now';
            } else if (diffMins < 60) {
                return `${diffMins} min ago`;
            } else if (diffHours < 24) {
                return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
            } else {
                return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
            }
        } catch (e) {
            return 'N/A';
        }
    }

    getCancelEligibilityMessage(order) {
        if (!order) return '';

        if (!['pending', 'received'].includes(order.state)) {
            if (order.state === 'cancelled') {
                return _t('Order is already cancelled');
            } else if (order.state === 'paid') {
                return _t('Order is already paid and cannot be cancelled');
            } else if (order.state === 'hold') {
                return _t('Order is on hold - use Restore Order to resume it');
            } else if (order.state === 'restored') {
                return _t('Order has been restored');
            }
            return _t('Order cannot be cancelled');
        }

        const editTimeMinutes = this.pos.config.edit_time_minutes || 20;
        const orderDate = new Date(order.create_date);
        const now = new Date();
        const diffMins = Math.floor((now - orderDate) / 60000);

        if (diffMins > editTimeMinutes) {
            return _t('Order is too old to cancel (edit window: %s minutes)', editTimeMinutes);
        }

        return '';
    }
}

registry.category("pos_screens").add("TrackOrdersScreen", TrackOrdersScreen);
