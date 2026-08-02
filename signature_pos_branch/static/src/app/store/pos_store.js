/** @odoo-module **/

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { syncBranchSequenceWithBackend, syncBranchDailySequenceWithBackend } from "@signature_pos_branch/app/models/pos_order";

// Patch PosStore to log when branches are loaded and sync sequences
patch(PosStore.prototype, {
    async setup() {
        await super.setup(...arguments);

        const branches = this.models['pos.branch']?.getAll();

        if (branches && branches.length > 0) {
            // Sync each branch sequence with backend
            for (const branch of branches) {
                if (branch.start_sequence && branch.end_sequence) {
                    // Sync with backend to get the latest sequence number
                    await syncBranchSequenceWithBackend(this, branch);
                }

                // Always sync daily sequence (no start/end range requirement)
                await syncBranchDailySequenceWithBackend(this, branch);
            }
        }

        if (this.config.branch_id) {
            // Get branch ID - handle both object {id: X} and plain number formats
            const branchId = typeof this.config.branch_id === 'object'
                ? this.config.branch_id.id || this.config.branch_id[0]
                : this.config.branch_id;

            const currentBranch = branches?.find(b => b.id === branchId);
            if (!currentBranch) {
                console.error('[POS BRANCH] Branch not found in loaded data! Branch ID:', branchId);
                console.error('[POS BRANCH] Available branch IDs:', branches?.map(b => b.id));
            }
        }
    },

});
// Sequences are assigned purely by the backend in _complete_values_from_session
// (only when the order has lines) to avoid consuming sequence numbers for empty
// placeholder orders created by add_new_order().
