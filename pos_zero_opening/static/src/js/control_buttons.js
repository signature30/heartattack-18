/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { NumberPopup } from "@point_of_sale/app/utils/input_popups/number_popup";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { GlobalDiscountDialog } from "./discount_popup";

patch(ControlButtons.prototype, {
    async clickDiscount() {
        this.dialog.add(GlobalDiscountDialog, {
            title: _t("Select Discount Type"),
            onSelect: async (type) => {
                if (type === "percentage") {
                    return this.openPercentagePopup();
                }
                if (type === "amount") {
                    return this.openAmountPopup();
                }
            },
        });
    },

    async openPercentagePopup() {
        this.dialog.add(NumberPopup, {
            title: _t("Discount Percentage"),
            startingValue: this.pos.config.discount_pc,
            getPayload: (num) => {
                const pc = Math.max(0, Math.min(100, Number(num) || 0));
                this.apply_percentage_discount(pc);
            },
        });
    },

    async openAmountPopup() {
        this.dialog.add(NumberPopup, {
            title: _t("Discount Amount"),
            startingValue: 0,
            getPayload: (num) => {
                const amount = Math.abs(Number(num) || 0);
                this.apply_amount_discount(amount);
            },
        });
    },

    async apply_percentage_discount(pc) {
        const order = this.pos.get_order();
        const discountProduct = this.pos.config.discount_product_id;
        
        if (!discountProduct) {
            this.dialog.add(AlertDialog, {
                title: _t("Discount Product Not Found"),
                body: _t("The configured discount product could not be found."),
            });
            return;
        }
        const linesToRemove = order.lines.filter(
            (line) => line.product_id && line.product_id.id === discountProduct.id
        );
        linesToRemove.forEach((line) => order.removeOrderline(line));
        const linesByTax = order.get_orderlines_grouped_by_tax_ids();        
        for (const [tax_ids, lines] of Object.entries(linesByTax)) {
            const tax_ids_array = tax_ids.split(",").filter(Boolean).map(Number);
            const baseToDiscount = order.calculate_base_amount(
                lines.filter((l) => l.isGlobalDiscountApplicable())
            );
            const taxes = tax_ids_array
                .map((id) => this.pos.models["account.tax"].get(id))
                .filter(Boolean);
            const discount = (-pc / 100.0) * baseToDiscount;
            if (discount < 0) {
                await this.pos.addLineToCurrentOrder(
                    { product_id: discountProduct, price_unit: discount, tax_ids: [["link", ...taxes]] },
                    { merge: false }
                );
            }
        }
    },
    async apply_amount_discount(amount) {
        const order = this.pos.get_order();
        const discountProduct = this.pos.config.discount_product_id;
        if (!discountProduct) {
            this.dialog.add(AlertDialog, {
                title: _t("Missing Discount Product"),
                body: _t("Configure discount product in POS settings."),
            });
            return;
        }
        const linesToRemove = order.lines.filter(
            (line) => line.product_id && line.product_id.id === discountProduct.id
        );
        linesToRemove.forEach((line) => order.removeOrderline(line));
        await this.pos.addLineToCurrentOrder(
            { product_id: discountProduct },
            { 
                quantity: 1,
                price_unit: -Math.abs(amount),
                merge: false 
            }
        );
    },
});
