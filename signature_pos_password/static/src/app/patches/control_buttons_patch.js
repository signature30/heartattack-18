/** @odoo-module */

import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { PasswordPopup } from "@signature_pos_password/app/popups/password_popup";

patch(ControlButtons.prototype, {
    /**
     * Check password before applying global discount
     * This patches the method from pos_discount module (if installed)
     */
    async clickDiscount() {
        // Check if pos_discount module is installed and global discount is locked
        if (
            this.pos.config.lock_global_discount &&
            this.pos.config.lock_global_discount_password &&
            typeof super.clickDiscount === "function"
        ) {
            const isAuthorized = await this.showPasswordPopup(
                "Global Discount Password Required",
                "Enter password to apply global discount",
                this.pos.config.lock_global_discount_password
            );
            if (!isAuthorized) {
                return;
            }
        }

        // Only call super if the method exists (pos_discount module is installed)
        if (typeof super.clickDiscount === "function") {
            return await super.clickDiscount(...arguments);
        }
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
