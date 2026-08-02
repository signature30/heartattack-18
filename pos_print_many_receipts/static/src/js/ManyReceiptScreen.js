/** @odoo-module **/

import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { patch } from "@web/core/utils/patch";
import { useTrackedAsync } from "@point_of_sale/app/utils/hooks";

patch(ReceiptScreen.prototype, {
    setup() {
        super.setup();
        const config = this.pos.config;

        // Redefine doFullPrint only if allowed
        this.doFullPrint = useTrackedAsync(async () => {
            try {
                // Default to single print if option disabled
                const count = config.allow_print_receipt_per_order
                    ? (config.number_receipt_printing || 1)
                    : 1;

                for (let i = 0; i < count; i++) {
                    await this.pos.printReceipt();
                }
                return true;
            } catch (err) {
                console.error("Printing error:", err);
                await this.showPopup("ErrorPopup", {
                    title: this.env._t("Printing Error"),
                    body: this.env._t(
                        "Receipt could not be printed. Please check printer or browser settings."
                    ),
                });
                return false;
            }
        });
    },
});
