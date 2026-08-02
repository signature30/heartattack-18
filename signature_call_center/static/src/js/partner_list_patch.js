/** @odoo-module **/

import { PartnerList } from "@point_of_sale/app/screens/partner_list/partner_list";
import { patch } from "@web/core/utils/patch";

console.log('[PARTNER_LIST_PATCH] Module loaded - will patch PartnerList');

// Patch PartnerList to handle delivery person assignment for transferred orders
patch(PartnerList.prototype, {
    async clickPartner(partner) {
        const currentOrder = this.pos.get_order();
        const isTransferredOrder = currentOrder && currentOrder.transferred_order_id;
        const oldPartner = currentOrder?.partner_id;

        console.log('[PARTNER_LIST_PATCH] Partner selected:', {
            partner_id: partner?.id,
            partner_name: partner?.name,
            currentOrder: currentOrder?.name,
            isTransferredOrder: !!isTransferredOrder,
            transferred_order_id: currentOrder?.transferred_order_id,
            oldPartner_id: oldPartner?.id
        });

        // If this is a transferred order and we're assigning a partner
        // Compare by ID to avoid object reference issues
        const partnerChanged = !oldPartner || !partner || (oldPartner.id !== partner.id);

        if (isTransferredOrder && partner && partnerChanged) {
            console.log('[DELIVERY PERSON] Assigning delivery person to transferred order:', {
                transferred_order_id: currentOrder.transferred_order_id,
                partner_id: partner.id,
                partner_name: partner.name
            });

            try {
                // Call backend to assign delivery balance to this delivery person
                const result = await this.pos.data.call(
                    'pos.session',
                    'assign_delivery_person_to_order',
                    [currentOrder.transferred_order_id, partner.id]
                );

                if (result && result.success) {
                    if (result.already_assigned) {
                        console.log('[DELIVERY PERSON] Re-selected same partner, no balance change');
                    } else if (result.transferred) {
                        console.log('[DELIVERY PERSON] Transferred delivery balance to new partner:', {
                            delivery_amount: result.delivery_amount,
                            new_delivery_balance: result.delivery_balance
                        });
                    } else {
                        console.log('[DELIVERY PERSON] Backend assigned delivery balance:', {
                            delivery_amount: result.delivery_amount,
                            new_delivery_balance: result.delivery_balance
                        });
                    }

                    // Refresh partner data to get updated delivery_balance and total_due
                    const partnerData = await this.pos.data.searchRead(
                        'res.partner',
                        [['id', '=', partner.id]],
                        ['delivery_balance', 'total_due']
                    );

                    if (partnerData && partnerData.length > 0) {
                        partner.delivery_balance = partnerData[0].delivery_balance;
                        partner.total_due = partnerData[0].total_due;

                        console.log('[DELIVERY PERSON] Updated delivery person balance:', {
                            partner_id: partner.id,
                            delivery_balance: partner.delivery_balance,
                            total_due: partner.total_due,
                            settleable: partner.total_due - partner.delivery_balance
                        });
                    }

                    // If partner changed, refresh old partner too
                    if (result.transferred && oldPartner) {
                        const oldPartnerData = await this.pos.data.searchRead(
                            'res.partner',
                            [['id', '=', oldPartner.id]],
                            ['delivery_balance', 'total_due']
                        );

                        if (oldPartnerData && oldPartnerData.length > 0) {
                            oldPartner.delivery_balance = oldPartnerData[0].delivery_balance;
                            oldPartner.total_due = oldPartnerData[0].total_due;
                            console.log('[DELIVERY PERSON] Updated old partner balance:', {
                                partner_id: oldPartner.id,
                                delivery_balance: oldPartner.delivery_balance
                            });
                        }
                    }
                } else {
                    console.warn('[DELIVERY PERSON] Backend assignment failed:', result);
                }
            } catch (error) {
                console.error('[DELIVERY PERSON] Failed to assign delivery balance:', error);
            }
        } else if (isTransferredOrder && !partnerChanged) {
            console.log('[DELIVERY PERSON] Same partner re-selected, skipping backend call');
        }

        // Call parent implementation to actually select the partner
        return super.clickPartner(...arguments);
    },
});
