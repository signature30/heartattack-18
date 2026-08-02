/** @odoo-module **/

import { ProductCard } from "@point_of_sale/app/generic_components/product_card/product_card";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";

/**
 * Patch ProductCard so the Call Center can mark products that are hidden
 * in the target branch as unavailable (greyed-out overlay, non-clickable).
 */
patch(ProductCard.prototype, {
    setup() {
        super.setup(...arguments);
        try {
            this.pos = usePos();
        } catch (_e) {
            this.pos = null;
        }
    },

    /**
     * True when this product is hidden in the currently targeted branch POS session.
     * Always false outside Call Center mode.
     */
    get isHiddenInTargetPos() {
        if (!this.pos?.config?.is_call_center) {
            return false;
        }
        const order = this.pos?.get_order?.();
        if (!order?.targetPosHiddenProductIds) {
            return false;
        }
        const id =
            typeof this.props.productId === "number"
                ? this.props.productId
                : parseInt(this.props.productId, 10);
        return order.targetPosHiddenProductIds.has(id);
    },
});
