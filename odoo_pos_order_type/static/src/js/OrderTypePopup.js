/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { Component, onWillStart, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

export class OrderTypePopup extends Component {
    static template = "odoo_pos_order_type.OrderTypePopup";
    static components = { Dialog };

    static props = {
        title: String,
        buttons: { type: Array, optional: true },
        getPayload: Function,
        close: Function,
    };
    static defaultProps = {
        confirmText: _t("Ok"),
        cancelText: _t("Discard"),
        buttons: [],
    };

    setup() {
        super.setup();
        this.pos = usePos();
        this.orm = useService("orm");
        const order = this.pos.get_order();
        this.state = useState({
            types : [],
            selectedId: order?.pos_order_type || false,
            selectedName: "",
        });
        onWillStart(this.onWillStart);
    }
    async onWillStart() {
        const order = this.pos.get_order();
        const types = await this.orm.silent.call("pos.order.type", "search_read", [], {
            fields: ["id", "name", "type"],
            domain: [],
        });
        if (types) {this.state.types = types;}
        if (order && order.pos_order_type) {
            this.state.selectedId = order.pos_order_type;
            const selectedType = types.find(t => t.id === order.pos_order_type);
            if (selectedType) {
                this.state.selectedName = selectedType.name;
            }
        }
    }
    onClickOrderType(ev){
        const id = parseInt(ev.currentTarget.dataset.id);
        const name = ev.currentTarget.dataset.name;
        this.state.selectedId = id;
        this.state.selectedName = name;
        const rowElements = document.querySelectorAll('tr.o_order_types');
        Array.prototype.forEach.call(rowElements, function(node) {
            node.classList.remove('o_ordertype_selected');
        });
        ev.currentTarget.classList.add('o_ordertype_selected');
    }

    async confirm() {
        if (!this.state.selectedId) {
            return;
        }
        this.props.getPayload({
            id: this.state.selectedId,
            name: this.state.selectedName
        });
        this.props.close();
    }
    async cancel() {
        this.props.close();
    }
}
