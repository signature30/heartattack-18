/** @odoo-module */

import { LoginScreen } from "@point_of_sale/app/screens/login_screen/login_screen";
import { CashierSelectionPopup } from "@search_pos_cashier_name/app/popups/cashier_selection_popup";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

patch(LoginScreen.prototype, {
    async selectUser() {
        const list = this.getCashierSelectionList();
        if (!list.length) {
            this.selectOneCashier(this.pos.user);
            return;
        }
        if (list.length === 1) {
            this.selectOneCashier(list[0].item);
            return;
        }
        const cashier = await new Promise((resolve) => {
            this.dialog.add(CashierSelectionPopup, {
                title: _t("Select Cashier"),
                list,
                getPayload: (payload) => resolve(payload),
            });
        });
        if (cashier) {
            this.selectOneCashier(cashier);
        }
    },
    getCashierSelectionList() {
        const users = this.pos.models["res.users"].getAll();
        return users.map((user) => ({
            id: user.id,
            label: user.name,
            description: user.login,
            isSelected: this.pos.cashier && this.pos.cashier.id === user.id,
            item: user,
        }));
    },
});

