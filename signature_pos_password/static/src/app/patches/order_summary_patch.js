/** @odoo-module */

import { OrderSummary } from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import { patch } from "@web/core/utils/patch";
import { PasswordPopup } from "@signature_pos_password/app/popups/password_popup";

patch(OrderSummary.prototype, {
    /**
     * Check password before changing sign (+/-)
     * Override the number buffer handler to intercept sign changes
     */
    _handleNegationOnFirstInput(buffer, key, selectedLine) {
        if (buffer === "-0" && key === "-") {
            if (this.pos.config.lock_change_sign && this.pos.config.lock_change_sign_password) {
                // Store the current value before password check
                const currentValue = this.pos.numpadMode === "quantity" && !selectedLine.refunded_orderline_id
                    ? selectedLine.get_quantity()
                    : this.pos.numpadMode === "discount"
                    ? selectedLine.get_discount()
                    : this.pos.numpadMode === "price"
                    ? selectedLine.get_unit_price()
                    : 0;

                // Trigger async password check
                this._checkSignChangePassword(selectedLine);

                // Return the current value as string to prevent default behavior
                // This prevents the buffer from being processed further
                return currentValue.toString();
            }
        }
        return super._handleNegationOnFirstInput(...arguments);
    },

    /**
     * Async handler for sign change password check
     */
    async _checkSignChangePassword(selectedLine) {
        const isAuthorized = await this.showPasswordPopup(
            "Change Sign Password Required",
            "Enter password to change quantity sign (+/-)",
            this.pos.config.lock_change_sign_password
        );

        if (isAuthorized) {
            // Manually apply the sign change
            if (this.pos.numpadMode === "quantity" && !selectedLine.refunded_orderline_id) {
                selectedLine.set_quantity(selectedLine.get_quantity() * -1);
            } else if (this.pos.numpadMode === "discount") {
                selectedLine.set_discount(selectedLine.get_discount() * -1);
            } else if (this.pos.numpadMode === "price") {
                selectedLine.set_unit_price(selectedLine.get_unit_price() * -1);
            }
        }
        // Always reset the number buffer after password check
        this.numberBuffer.reset();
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
