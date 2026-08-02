/** @odoo-module */

import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { patch } from "@web/core/utils/patch";
import { useState } from "@odoo/owl";

patch(SelectionPopup, {
    template: "search_pos_cashier_name.SelectionPopup",
});

patch(SelectionPopup.prototype, {
    setup() {
        const preselected = this.props.list.find((item) => item.isSelected);
        this.state = useState({
            selectedId: preselected ? preselected.id : undefined,
            search: "",
        });
    },
    get filteredList() {
        const search = (this.state.search || "").toLowerCase();
        if (!search) {
            return this.props.list;
        }
        return this.props.list.filter((item) =>
            String(item.label || "").toLowerCase().includes(search)
        );
    },
    selectItem(itemId) {
        this.state.selectedId = itemId;
        this.confirm();
    },
    computePayload() {
        const selected = this.props.list.find((item) => this.state.selectedId === item.id);
        return selected && selected.item;
    },
});
