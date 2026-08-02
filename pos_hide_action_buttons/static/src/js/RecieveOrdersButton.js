/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { _t } from "@web/core/l10n/translation";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { BACKSPACE, getButtons, DEFAULT_LAST_ROW } from "@point_of_sale/app/generic_components/numpad/numpad";
import { ActionpadWidget } from "@point_of_sale/app/screens/product_screen/action_pad/action_pad";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },
    get isRefundVisible() {
        const cashier = this.pos.get_cashier();
        return !this.pos.config.hide_refund && !cashier?.hide_refund;
    },
});

patch(TicketScreen.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },
    get isRefundVisible() {
        const cashier = this.pos.get_cashier();
        return !this.pos.config.hide_refund && !cashier?.hide_refund;
    },
});

patch(ProductScreen.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },
    getNumpadButtons() {
        const colorClassMap = {
            [this.env.services.localization.decimalPoint]: "o_colorlist_item_color_transparent_6",
            Backspace: "o_colorlist_item_color_transparent_1",
            "-": "o_colorlist_item_color_transparent_3",
        };
        if(this.pos?.config?.hide_sign){
            let lastRow = [...DEFAULT_LAST_ROW];
            lastRow[0] = { value: "", disabled: true };
            return getButtons(lastRow, [
                { value: "quantity", text: _t("Qty") },
                { value: "discount", text: _t("%"), disabled: !this.pos.config.manual_discount },
                {
                    value: "price",
                    text: _t("Price"),
                    disabled: !this.pos.cashierHasPriceControlRights(),
                },
                BACKSPACE,
            ]).map((button) => ({
                ...button,
                class: `
                    ${colorClassMap[button.value] || ""}
                `
            }));
        }
        return getButtons(DEFAULT_LAST_ROW, [
            { value: "quantity", text: _t("Qty") },
            { value: "discount", text: _t("%"), disabled: !this.pos.config.manual_discount },
            {
                value: "price",
                text: _t("Price"),
                disabled: !this.pos.cashierHasPriceControlRights(),
            },
            BACKSPACE,
        ]).map((button) => ({
            ...button,
            class: `
                ${colorClassMap[button.value] || ""}
                ${this.pos.numpadMode === button.value ? "active" : ""}
                ${button.value === "quantity" ? "numpad-qty rounded-0 rounded-top mb-0" : ""}
                ${button.value === "price" ? "numpad-price rounded-0 rounded-bottom mt-0" : ""}
                ${
                    button.value === "discount"
                        ? "numpad-discount my-0 rounded-0 border-top border-bottom"
                        : ""
                }
            `,
        }));
    }
});

patch(ActionpadWidget.prototype, {
    get swapButton() {
        const config = this.pos.config;
        // otherwise follow the default restaurant logic
        return (
            this.pos.config.module_pos_restaurant &&
            this.props.actionName !== 'Refund'
        );
    },
   get swapButtonClasses() {
        const classes = {
            "highlight btn-primary justify-content-between": this.displayCategoryCount.length,
            "btn-light pe-none disabled justify-content-center": !this.displayCategoryCount.length,
            altlight: !this.hasChangesToPrint && this.currentOrder?.hasSkippedChanges(),
        };
        if (this.displayCategoryCount.length > 0) {
            const hasNegativeChange = this.displayCategoryCount.some(categoryLine => 
                categoryLine.count < 0
            );
            const cashier = this.pos.get_cashier();
            const hasDineInAccess = cashier?.has_dinein_access === true;
            if (hasNegativeChange && !hasDineInAccess) {
                delete classes["highlight btn-primary justify-content-between"];
                classes["btn-secondary pe-none disabled opacity-75 justify-content-center"] = true;
            }
        }
        return classes;
    },
});