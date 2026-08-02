/** @odoo-module */

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class CashierSelectionPopup extends Component {
    static template = "search_pos_cashier_name.CashierSelectionPopup";
    static components = { Dialog };
    static props = {
        title: { type: String, optional: true },
        list: { type: Array, optional: true },
        getPayload: Function,
        close: Function,
    };
    static defaultProps = {
        title: _t("Select Cashier"),
        list: [],
    };

    setup() {
        this.state = useState({ search: "" });
    }

    get filteredList() {
        const search = (this.state.search || "").toLowerCase();
        if (!search) {
            return this.props.list;
        }
        return this.props.list.filter((item) =>
            (item.label || "").toLowerCase().includes(search)
        );
    }

    selectItem(itemId) {
        const selected = this.props.list.find((item) => item.id === itemId);
        const payload = selected && selected.item;
        this.props.getPayload(payload);
        this.props.close();
    }
}

