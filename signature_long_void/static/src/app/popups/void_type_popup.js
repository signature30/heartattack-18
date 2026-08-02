import { Component } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class VoidTypePopup extends Component {
    static template = "signature_long_void.VoidTypePopup";
    static components = { Dialog };
    static props = {
        title: { type: String, optional: true },
        body: { type: String, optional: true },
        getPayload: Function,
        close: Function,
    };
    static defaultProps = {
        title: _t("Select Void Type"),
        body: _t("Please select the type of void for this refund:"),
    };

    selectVoidType(voidType) {
        this.props.getPayload(voidType);
        this.props.close();
    }

    cancel() {
        this.props.getPayload(null);
        this.props.close();
    }
}
