/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";

patch(PosStore.prototype, {
    async sendOrderInPreparationUpdateLastChange(order, ...args) {
        const result = await super.sendOrderInPreparationUpdateLastChange(order, ...args);

        try {
            const isTransferred = !!order?.transferred_order_id;
            const hasTable = !!order?.table_id;
            const posReference = order?.name;

            if (!isTransferred && hasTable && posReference) {
                await this.data.call(
                    "pos.order",
                    "action_print_and_mark_hall_preparation_by_reference",
                    [posReference]
                );

                console.log(
                    "[HALL PREPARATION PRINT] printed and marked by reference:",
                    posReference
                );
            } else {
                console.log(
                    "[HALL PREPARATION PRINT] skipped",
                    {
                        isTransferred,
                        hasTable,
                        posReference,
                        server_id: order?.server_id,
                    }
                );
            }
        } catch (error) {
            console.error("[HALL PREPARATION PRINT] failed:", error);
        }

        return result;
    },
});