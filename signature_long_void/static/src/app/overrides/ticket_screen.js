import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { VoidTypePopup } from "@signature_long_void/app/popups/void_type_popup";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";

patch(TicketScreen.prototype, {
    async onDoRefund() {
        const order = this.getSelectedOrder();

        // Check if long_void is enabled in POS config
        if (this.pos.config.long_void && order && this._isRefundAction()) {
            // Show popup to select void type
            const voidType = await new Promise((resolve) => {
                this.dialog.add(VoidTypePopup, {
                    getPayload: (payload) => resolve(payload),
                });
            });

            if (voidType) {
                // If Long Void selected, show confirmation
                if (voidType === 'long') {
                    const confirmed = await new Promise((resolve) => {
                        this.dialog.add(ConfirmationDialog, {
                            title: _t("Confirm Long Void"),
                            body: _t("Are you sure you want to process this as a LONG VOID? The returned items will be automatically scrapped and cannot be resold."),
                            confirm: () => resolve(true),
                            cancel: () => resolve(false),
                        });
                    });

                    if (!confirmed) {
                        // User cancelled, don't proceed with refund
                        return;
                    }
                }

                // Store the void type selection temporarily
                this.pos._tempVoidType = voidType;

                // Continue with normal refund process
                await super.onDoRefund(...arguments);

                // Clean up temp variable
                delete this.pos._tempVoidType;
            }
        } else {
            // Normal refund process (no long_void enabled)
            await super.onDoRefund(...arguments);
        }
    },

    postRefund(destinationOrder) {
        // Set the void_type on the refund order if one was selected
        if (this.pos._tempVoidType) {
            destinationOrder.void_type = this.pos._tempVoidType;
            console.log('Long Void: Setting void_type on order:', destinationOrder.void_type);
        }
        super.postRefund(...arguments);
    },

    _isRefundAction() {
        // Check if user has selected items to refund
        const order = this.getSelectedOrder();
        if (!order) {
            return false;
        }

        // Check if this is actually a refund operation
        return this.getHasItemsToRefund();
    }
});
