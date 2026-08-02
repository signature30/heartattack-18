/** @odoo-module **/

import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

// Store branch sequence state in memory (for fallback only)
const branchSequenceState = {};
const branchDailySequenceState = {};

async function syncBranchSequenceWithBackend(pos, branch) {
    if (!branch || !branch.start_sequence || !branch.end_sequence) {
        return;
    }

    try {
        const currentSeq = await pos.data.call('pos.branch', 'get_current_sequence_number', [branch.id]);

        if (branchSequenceState[branch.id]) {
            branchSequenceState[branch.id].current = currentSeq;
        } else {
            branchSequenceState[branch.id] = {
                current: currentSeq,
                lastResetDate: null,
            };
        }
    } catch (error) {
        console.error(`[POS BRANCH] Failed to sync sequence with backend:`, error);
        // Fallback to local state or branch current_sequence
        if (!branchSequenceState[branch.id]) {
            branchSequenceState[branch.id] = {
                current: branch.current_sequence || branch.start_sequence,
                lastResetDate: null,
            };
        }
    }
}

async function syncBranchDailySequenceWithBackend(pos, branch) {
    if (!branch) {
        return;
    }

    try {
        const currentDailySeq = await pos.data.call('pos.branch', 'get_current_daily_sequence_number', [branch.id]);

        if (branchDailySequenceState[branch.id]) {
            branchDailySequenceState[branch.id].current = currentDailySeq;
        } else {
            branchDailySequenceState[branch.id] = {
                current: currentDailySeq,
                lastResetDate: null,
            };
        }
    } catch (error) {
        console.error(`[POS BRANCH] Failed to sync daily sequence with backend:`, error);
        // Fallback to local state or branch current_daily_sequence
        if (!branchDailySequenceState[branch.id]) {
            branchDailySequenceState[branch.id] = {
                current: branch.current_daily_sequence || 1,
                lastResetDate: null,
            };
        }
    }
}

// Patch PosOrder to handle branch fields
patch(PosOrder.prototype, {
    export_for_printing(baseUrl, headerData) {
        const receiptData = super.export_for_printing(baseUrl, headerData);

        // Determine whether this is a void/refund order by checking if any
        // line references an original order line it refunds.
        const isVoidOrder = Array.isArray(this.lines) &&
            this.lines.some(l => l.refunded_orderline_id);

        // Add branch tracking number to receipt data.
        // For normal orders: include when the value is a positive integer.
        // For void/refund orders: always include (value will be 0) so the
        // receipt can display "0 (VOID)" as a clear identifier.
        if (this.branch_tracking_number) {
            receiptData.branch_tracking_number = this.branch_tracking_number;
        } else if (isVoidOrder) {
            receiptData.branch_tracking_number = 0;
            receiptData.is_void_order = true;
        }

        // Add daily branch tracking number to receipt data.
        if (this.daily_branch_tracking_number) {
            receiptData.daily_branch_tracking_number = this.daily_branch_tracking_number;
        } else if (isVoidOrder) {
            receiptData.daily_branch_tracking_number = 0;
        }

        return receiptData;
    },
});

// Export sync functions for use in PosStore
export { syncBranchSequenceWithBackend, syncBranchDailySequenceWithBackend };
