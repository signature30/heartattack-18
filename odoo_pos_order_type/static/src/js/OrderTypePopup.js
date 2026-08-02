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
        this.pos = usePos();
        this.orm = useService("orm");
        const order = this.pos.get_order();
        this.state = useState({
            types: [],
            selected: order?.pos_order_type || null,
        });
        onWillStart(() => this.onWillStart());
    }
    // Load order types from pos config
    async onWillStart() {
        const configId = this.pos.config.id;
        // for some reason, it does not load fields when session starts, need to grab those by rpc
        const [cfg] = await this.orm.silent.call(
            "pos.config",
            "read",
            [[configId], ["allow_pos_order_type", "pos_order_type_ids", "pos_default_order_type_id"]]
        );

        if (!cfg?.allow_pos_order_type || !cfg.pos_order_type_ids?.length) {
            this.state.types = [];
            this.state.selected = null;
            return;
        }
        const types = await this.orm.silent.call(
            "pos.order.type",
            "search_read",
            [[["id", "in", cfg.pos_order_type_ids]]],
            { fields: ["id", "name"] }
        );
        const defaultId = Array.isArray(cfg.pos_default_order_type_id)
            ? cfg.pos_default_order_type_id[0]
            : cfg.pos_default_order_type_id || null;
        const currentOrder = this.pos.get_order();
        const currentTypeId = currentOrder?.pos_order_type || null;
        this.state.types = types;
        this.state.selected = currentTypeId || defaultId;
    }
    onClickOrderType(ev){
        this.state.dataset = ev.currentTarget.dataset;
        const rowElements = document.querySelectorAll('tr.o_order_types');
        Array.prototype.forEach.call(rowElements, function(node) {
            node.classList.remove('o_ordertype_selected','o_ordertype_selected_x');
        });
        ev.currentTarget.classList.add('o_ordertype_selected');
    }
    async confirm() {
        var self = this;
        if (self.state.dataset.length === 0){
            self.popup.add(ErrorPopup, {
                title: _t("Error"),
                body: _t('Please select an order type to proceed.'),
            });
        }
        this.props.getPayload(self.state.dataset);
        self.props.close();
    }
    async cancel() {
        this.props.close();
    }
}
