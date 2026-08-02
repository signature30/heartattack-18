/** @odoo-module **/

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async setup() {
        await super.setup(...arguments);

        // Initialize customer_call_centers array
        if (!this.db) {
            this.db = {};
        }
        this.db.customer_call_centers = [];

        // Load call center specific data if this POS is a call center
        if (this.config.is_call_center) {
            try {
                // Load customer call center records
                const customerCallCenters = await this.data.searchRead(
                    'customer.call.center',
                    [],
                    [
                        'id',
                        'customer_name',
                        'mobile',
                        'mobile2',
                        'address',
                        'address2',
                        'area_id',
                        'area2_id',
                        'area_name',
                        'area2_name',
                    ]
                );

                this.db.customer_call_centers = customerCallCenters || [];
            } catch (error) {
                console.error("Failed to load customer call centers:", error);
                this.db.customer_call_centers = [];
            }
        }
    },
    
    async transferOrderToPos(customerCallCenterId, orderData, oldTransferredOrderId = null, routeIndex = 1) {
        /**
         * Transfer an order to another POS session
         * @param {Number} customerCallCenterId - Customer call center ID
         * @param {Object} orderData - Order data to transfer
         * @param {Number|null} oldTransferredOrderId - ID of old transferred order if this is a re-transfer
         */

        if (!this.db.customer_call_centers || this.db.customer_call_centers.length === 0) {
            throw new Error("No customer call centers loaded");
        }

        const customer = this.db.customer_call_centers.find((c) => c.id === customerCallCenterId);
        if (!customer) {
            throw new Error("Invalid customer call center");
        }

        const deliveryOrderType = orderData.delivery_order_type;
        if (!deliveryOrderType) {
            throw new Error("Delivery order type is not set");
        }

        let targetPosId = null;
        const selectedRouteIndex = routeIndex === 2 ? 2 : 1;
        const areaField = selectedRouteIndex === 2 ? customer.area2_id : customer.area_id;

        const areaId = Array.isArray(areaField) ? areaField[0] : areaField || false;

        if (areaId) {
            const fields = deliveryOrderType === "pickup"
                ? ["pickup_pos_config_id", "pos_config_id"]
                : ["pos_config_id"];

            const areas = await this.data.searchRead(
                "customer.area",
                [["id", "=", areaId]],
                fields
            );

            if (areas.length) {
                const area = areas[0];
                if (deliveryOrderType === "pickup") {
                    if (area.pickup_pos_config_id) {
                        targetPosId = Array.isArray(area.pickup_pos_config_id)
                            ? area.pickup_pos_config_id[0]
                            : area.pickup_pos_config_id;
                    } else if (area.pos_config_id) {
                        targetPosId = Array.isArray(area.pos_config_id)
                            ? area.pos_config_id[0]
                            : area.pos_config_id;
                    }
                } else if (area.pos_config_id) {
                    targetPosId = Array.isArray(area.pos_config_id)
                        ? area.pos_config_id[0]
                        : area.pos_config_id;
                }
            }
        }

        if (!targetPosId) {
            throw new Error("No valid POS configuration found for transfer");
        }

        // Get the active session for the target POS
        const sessions = await this.data.searchRead("pos.session", [
            ["config_id", "=", targetPosId],
            ["state", "=", "opened"],
        ], ["id"]);


        if (sessions.length === 0) {
            throw new Error("No active session found for the target POS");
        }


        const result = await this.data.call(
            'pos.session',
            'transfer_order_to_session',
            [sessions[0].id, orderData, customer, this.session.id, oldTransferredOrderId]
        );


        return result;
    },

    async applyTargetPosPricelistForCustomer(customerId, routeIndex, deliveryOrderType) {
        /**
         * Derive the target POS pricelist from customer + route + delivery type,
         * then apply it to the current order. This avoids any popup state/payload issues.
         */
        const order = this.get_order();
        if (!order) return;

        const customer = this.db.customer_call_centers.find(c => c.id === customerId);
        if (!customer) return;

        const selectedRouteIndex = routeIndex === 2 ? 2 : 1;
        const areaField = selectedRouteIndex === 2 ? customer.area2_id : customer.area_id;
        const areaId = Array.isArray(areaField) ? areaField[0] : (areaField || false);
        if (!areaId) return;

        const areaFields = deliveryOrderType === 'pickup'
            ? ['pickup_pos_config_id', 'pos_config_id']
            : ['pos_config_id'];

        const areas = await this.data.searchRead('customer.area', [['id', '=', areaId]], areaFields);
        if (!areas || !areas.length) return;

        const area = areas[0];
        let configField = null;
        if (deliveryOrderType === 'pickup') {
            configField = area.pickup_pos_config_id || area.pos_config_id || null;
        } else {
            configField = area.pos_config_id || null;
        }
        if (!configField) return;

        const configId = Array.isArray(configField) ? configField[0] : configField;

        const configs = await this.data.searchRead(
            'pos.config',
            [['id', '=', configId]],
            ['id', 'pricelist_id']
        );
        if (!configs || !configs.length) return;

        // Extract plain integer ID regardless of whether pricelist_id is a Proxy, array, or int
        const plField = configs[0].pricelist_id;
        let pricelistId = null;
        if (plField) {
            if (typeof plField === 'number') {
                pricelistId = plField;
            } else if (Array.isArray(plField)) {
                pricelistId = plField[0];
            } else if (typeof plField === 'object' && plField.id) {
                pricelistId = plField.id;
            }
        }
        if (!pricelistId) return;

        // Find pricelist in loaded models, or fetch from backend if not present
        let pricelist = this.models['product.pricelist'].find(p => p.id === pricelistId);
        if (!pricelist) {
            await this.data.callRelated(
                'pos.session',
                'get_target_pos_pricelist_data',
                [this.session.id, pricelistId, this.config.id]
            );
            pricelist = this.models['product.pricelist'].find(p => p.id === pricelistId);
        }

        if (pricelist) {
            order.set_pricelist(pricelist);
        }
    },

    async getReceivedOrders() {
        /**
         * Get received orders for current session
         */
        const result = await this.data.call(
            'pos.session',
            'get_received_orders',
            [this.session.id]
        );

        return result;
    },

    async loadTransferredOrders() {
        /**
         * Load transferred orders into the orders list for TicketScreen
         */
        const transferredOrders = await this.getReceivedOrders();

        if (!transferredOrders || transferredOrders.length === 0) {
            return [];
        }

        const posOrders = [];

        for (const transferredOrder of transferredOrders) {
            // Create a pseudo POS order for display in TicketScreen
            posOrders.push({
                id: `transferred_${transferredOrder.id}`,
                name: transferredOrder.name,
                partner_id: transferredOrder.partner_id,
                partner_name: transferredOrder.partner_name,
                date_order: transferredOrder.date_order,
                lines: transferredOrder.lines || [],
                note: transferredOrder.note || '',
                state: 'draft',
                is_transferred: true,
                transferred_order_id: transferredOrder.id,
                amount_total: this.calculateTransferredOrderTotal(transferredOrder),
            });
        }

        return posOrders;
    },

    /**
     * Resolve the target pos.config ID from customer + route + delivery type.
     * Returns null if the target cannot be determined.
     */
    async getTargetPosConfigId(customerId, routeIndex, deliveryOrderType) {
        const customer = this.db.customer_call_centers.find(c => c.id === customerId);
        if (!customer) return null;

        const idx = routeIndex === 2 ? 2 : 1;
        const areaField = idx === 2 ? customer.area2_id : customer.area_id;
        const areaId = Array.isArray(areaField) ? areaField[0] : (areaField || false);
        if (!areaId) return null;

        const areaFields =
            deliveryOrderType === 'pickup'
                ? ['pickup_pos_config_id', 'pos_config_id']
                : ['pos_config_id'];

        const areas = await this.data.searchRead(
            'customer.area', [['id', '=', areaId]], areaFields
        );
        if (!areas || !areas.length) return null;

        const area = areas[0];
        let configField =
            deliveryOrderType === 'pickup'
                ? area.pickup_pos_config_id || area.pos_config_id || null
                : area.pos_config_id || null;

        if (!configField) return null;
        return Array.isArray(configField) ? configField[0] : configField;
    },

    /**
     * Fetch hidden product IDs for a given POS config from the backend.
     * Requires signature_hide_product_from_pos to be installed.
     */
    async fetchHiddenProductIdsForConfig(targetPosConfigId) {
        if (!targetPosConfigId) return [];
        try {
            const ids = await this.data.call(
                'hide.product.pos',
                'get_hidden_product_ids_for_pos_config',
                [targetPosConfigId]
            );
            return ids || [];
        } catch (_e) {
            // Module may not be installed; degrade gracefully
            return [];
        }
    },

    /**
     * After a customer is selected, resolve the target POS and store the
     * list of products that are hidden there on the current order.
     * Components that render products (ProductCard) will read this set.
     */
    async updateHiddenProductsForCustomer(customerId, routeIndex, deliveryOrderType) {
        const order = this.get_order();
        if (!order || !this.config.is_call_center) return;

        const targetId = await this.getTargetPosConfigId(
            customerId, routeIndex, deliveryOrderType
        );
        const hiddenIds = await this.fetchHiddenProductIdsForConfig(targetId);
        order.targetPosHiddenProductIds = new Set(hiddenIds);
    },

    calculateTransferredOrderTotal(orderData) {
        if (!orderData.lines) return 0;
        return orderData.lines.reduce((sum, line) => {
            const lineTotal = line.qty * line.price_unit * (1 - (line.discount || 0) / 100);
            return sum + lineTotal;
        }, 0);
    },

//    getPartnerCredit(partner) {
//        /**
//         * Override to handle delivery balance display
//         * The delivery_balance is shown separately in the partner list
//         * Note: total_due already excludes delivery amount due to journal entry adjustments
//         */
//        const partnerInfos = super.getPartnerCredit(...arguments);
//
//        // No adjustment needed here because:
//        // 1. Journal entries already split delivery amount to separate account
//        // 2. Partner's total_due reflects only the restaurant amount (e.g., 115)
//        // 3. Delivery balance is tracked separately in delivery_balance field (e.g., 5)
//
//        return partnerInfos;
//    },
//
//    async refreshTotalDueOfPartner(partner) {
//        /**
//         * Override to also refresh delivery_balance when refreshing total_due
//         * This ensures delivery balance column updates when settling customer due
//         */
//
//        // Call parent to refresh total_due
//        const result = await super.refreshTotalDueOfPartner(...arguments);
//
//        // Also fetch and update delivery_balance
//        try {
//            const partnerData = await this.data.searchRead(
//                'res.partner',
//                [['id', '=', partner.id]],
//                ['delivery_balance']
//            );
//
//            if (partnerData && partnerData.length > 0) {
//                partner.delivery_balance = partnerData[0].delivery_balance;
//            }
//        } catch (error) {
//            console.error('[POS_STORE] Failed to refresh delivery_balance:', error);
//        }
//
//        return result;
//    }
});
