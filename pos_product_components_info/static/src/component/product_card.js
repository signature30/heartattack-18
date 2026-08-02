/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ProductCard } from "@point_of_sale/app/generic_components/product_card/product_card";
import { useService } from "@web/core/utils/hooks";
import { Component } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";

export class ComponentInfoDialog extends Component {
    static template = "pos_product_components_info.ComponentInfoDialog";
    static components = { Dialog };
    static props = {
        product: Object,
        info: [String, { value: false }],
        close: Function,
    };
}

patch(ProductCard.prototype, {
    setup() {
        super.setup();
        this.dialog = useService("dialog");
    },
    showComponentInfo(ev) {
        ev.stopPropagation();
        const product = this.props.product;
        this.dialog.add(ComponentInfoDialog, {
            product: product,
            info: product.component_info,
            close: () => {},
        });
    },
});