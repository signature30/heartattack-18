/** @odoo-module */

import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { patch } from "@web/core/utils/patch";
import { PasswordPopup } from "@signature_pos_password/app/popups/password_popup";

patch(ProductScreen.prototype, {
    /**
     * Check password before entering price or discount edit mode
     */
    async onNumpadClick(buttonValue) {
        // Check password when switching to discount mode
        if (buttonValue === "discount") {
            if (this.pos.config.lock_line_discount && this.pos.config.lock_line_discount_password) {
                const isAuthorized = await this.showPasswordPopup(
                    "Line Discount Password Required",
                    "Enter password to apply discount on order lines",
                    this.pos.config.lock_line_discount_password
                );
                if (!isAuthorized) {
                    return; // Don't switch to discount mode
                }
            }
        }

        // Check password when switching to price mode
        if (buttonValue === "price") {
            if (this.pos.config.lock_price && this.pos.config.lock_price_password) {
                const isAuthorized = await this.showPasswordPopup(
                    "Price Change Password Required",
                    "Enter password to change product prices",
                    this.pos.config.lock_price_password
                );
                if (!isAuthorized) {
                    return; // Don't switch to price mode
                }
            }
        }

        // Call the original method
        return await super.onNumpadClick(...arguments);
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
