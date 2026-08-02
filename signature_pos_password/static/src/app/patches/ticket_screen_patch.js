/** @odoo-module */

import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { patch } from "@web/core/utils/patch";
import { PasswordPopup } from "@signature_pos_password/app/popups/password_popup";

patch(TicketScreen.prototype, {
    /**
     * Check password before processing refund
     */
    async onDoRefund() {
        if (this.pos.config.lock_refund && this.pos.config.lock_refund_password) {
            const isAuthorized = await this.showPasswordPopup(
                "Refund Password Required",
                "Enter password to process refund",
                this.pos.config.lock_refund_password
            );
            if (!isAuthorized) {
                return;
            }
        }
        return await super.onDoRefund(...arguments);
    },

    /**
     * Helper method to show password popup
     */
    async showPasswordPopup(title, body, expectedPassword) {
        return new Promise((resolve) => {
            this.dialog.add(PasswordPopup, {
                title,
                body,
                expectedPassword,
                getPayload: (isAuthorized) => {
                    resolve(isAuthorized);
                },
                close: () => {
                    resolve(false);
                },
            });
        });
    },
});
