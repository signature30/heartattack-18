/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { PasswordPopup } from "@signature_pos_password/app/popups/password_popup";

patch(PosStore.prototype, {
    /**
     * Check password before deleting order
     */
    async onDeleteOrder(order) {
        if (this.config.lock_delete_order && this.config.lock_delete_order_password) {
            const isAuthorized = await this.showPasswordPopup(
                "Delete Order Password Required",
                "Enter password to delete this order",
                this.config.lock_delete_order_password
            );
            if (!isAuthorized) {
                return false;
            }
        }
        return await super.onDeleteOrder(...arguments);
    },

    /**
     * Check password before closing session
     */
    async closeSession() {
        if (this.config.lock_close_session && this.config.lock_close_session_password) {
            const isAuthorized = await this.showPasswordPopup(
                "Close Session Password Required",
                "Enter password to close this POS session",
                this.config.lock_close_session_password
            );
            if (!isAuthorized) {
                return;
            }
        }
        return await super.closeSession(...arguments);
    },

    /**
     * Check password before cash in/out operations
     */
    async cashMove() {
        if (this.config.lock_cashin_out && this.config.lock_cashin_out_password) {
            const isAuthorized = await this.showPasswordPopup(
                "Cash In/Out Password Required",
                "Enter password for cash in/out operation",
                this.config.lock_cashin_out_password
            );
            if (!isAuthorized) {
                return;
            }
        }
        return await super.cashMove(...arguments);
    },

    /**
     * Helper method to show password popup
     * @param {String} title - Popup title
     * @param {String} body - Popup body text
     * @param {String} expectedPassword - The correct password
     * @returns {Promise<Boolean>} - true if password is correct, false otherwise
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
