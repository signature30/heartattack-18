/** @odoo-module */

import { Component } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";

export class GlobalDiscountDialog extends Component {
    static template = "pos_discount_amount.GlobalDiscountDialog";
    static components = { Dialog };

    static props = {
        title: String,
        onSelect: Function,
        close: Function,
    };

    onClickPercentage() {
        this.props.onSelect("percentage");
        this.props.close();
    }

    onClickAmount() {
        this.props.onSelect("amount");
        this.props.close();
    }
}
