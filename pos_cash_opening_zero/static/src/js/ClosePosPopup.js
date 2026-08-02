/** @odoo-module */

import { ClosePosPopup } from "@point_of_sale/app/navbar/closing_popup/closing_popup";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
// const { ConnectionLostError, ConnectionAbortedError } = require('@web/core/network/rpc_service');
 import { onMounted } from "@odoo/owl";

patch(ClosePosPopup.prototype, {
    setup() {
        super.setup();
        onMounted(() => {this.autoFillCashCount();});
    },
    openDetailsPopup (){

    },
//    async closeSession() {
//        this.customerDisplay?.update({ closeUI: true });
//        // If there are orders in the db left unsynced, we try to sync.
//        const syncSuccess = await this.pos.push_orders_with_closing_popup();
//        if (!syncSuccess) {
//            return;
//        }
//        if (this.pos.config.cash_control) {
//            const response = await this.orm.call(
//                "pos.session",
//                "post_closing_cash_details",
//                [this.pos.pos_session.id],
//                {
//                    counted_cash: parseFloat(
//                        this.state.payments[this.props.default_cash_details.id].counted
//                    ),
//                }
//            );
//
//            if (!response.successful) {
//                return this.handleClosingError(response);
//            }
//        }
//
//        try {
//            await this.orm.call("pos.session", "update_closing_control_state_session", [
//                this.pos.pos_session.id,
//                this.state.notes,
//            ]);
//        } catch (error) {
//            // We have to handle the error manually otherwise the validation check stops the script.
//            // In case of "rescue session", we want to display the next popup with "handleClosingError".
//            // FIXME
//            if (!error.data && error.data.message !== "This session is already closed.") {
//                throw error;
//            }
//        }
//
//        try {
//            const bankPaymentMethodDiffPairs = this.props.other_payment_methods
//                .filter((pm) => pm.type == "bank")
//                .map((pm) => [pm.id, this.getDifference(pm.id)]);
//            const response = await this.orm.call("pos.session", "close_session_from_ui", [
//                this.pos.pos_session.id,
//                bankPaymentMethodDiffPairs,
//            ]);
//            if (!response.successful) {
//                return this.handleClosingError(response);
//            }
//            window.location = "/web#action=point_of_sale.action_client_pos_menu";
//        } catch (error) {
//            if (error instanceof ConnectionLostError) {
//                // Cannot redirect to backend when offline, let error handlers show the offline popup
//                // FIXME POSREF: doing this means closing again when online will redo the beginning of the method
//                // although it's impossible to close again because this.closeSessionClicked isn't reset to false
//                // The application state is corrupted.
//                throw error;
//            } else {
//                // FIXME POSREF: why are we catching errors here but not anywhere else in this method?
//                await this.popup.add(ErrorPopup, {
//                    title: _t("Closing session error"),
//                    body: _t(
//                        "An error has occurred when trying to close the session.\n" +
//                            "You will be redirected to the back-end to manually close the session."
//                    ),
//                });
//                window.location = "/web#action=point_of_sale.action_client_pos_menu";
//            }
//        }
//    },
//    async closeSession() {
//        this.pos._resetConnectedCashier();
//        if (this.pos.config.customer_display_type === "proxy") {
//            const proxyIP = this.pos.getDisplayDeviceIP();
//            fetch(`${deduceUrl(proxyIP)}/hw_proxy/customer_facing_display`, {
//                method: "POST",
//                headers: {
//                    Accept: "application/json",
//                    "Content-Type": "application/json",
//                },
//                body: JSON.stringify({ params: { action: "close" } }),
//            }).catch(() => {
//                console.log("Failed to send data to customer display");
//            });
//        }
//        // If there are orders in the db left unsynced, we try to sync.
//        const syncSuccess = await this.pos.push_orders_with_closing_popup();
//        if (!syncSuccess) {
//            return;
//        }
//        if (this.pos.config.cash_control) {
//            const response = await this.pos.data.call(
//                "pos.session",
//                "post_closing_cash_details",
//                [this.pos.session.id],
//                {
//                    counted_cash: parseFloat(
//                        this.state.payments[this.props.default_cash_details.id].counted
//                    ),
//                }
//            );
//
//            if (!response.successful) {
//                return this.handleClosingError(response);
//            }
//        }
//
//        try {
//            await this.pos.data.call("pos.session", "update_closing_control_state_session", [
//                this.pos.session.id,
//                this.state.notes,
//            ]);
//        } catch (error) {
//            // We have to handle the error manually otherwise the validation check stops the script.
//            // In case of "rescue session", we want to display the next popup with "handleClosingError".
//            // FIXME
//            if (!error.data && error.data.message !== "This session is already closed.") {
//                throw error;
//            }
//        }
//
//        try {
//            const bankPaymentMethodDiffPairs = this.props.non_cash_payment_methods
//                .filter((pm) => pm.type == "bank")
//                .map((pm) => [pm.id, this.getDifference(pm.id)]);
//            const response = await this.pos.data.call("pos.session", "close_session_from_ui", [
//                this.pos.session.id,
//                bankPaymentMethodDiffPairs,
//            ]);
//            if (!response.successful) {
//                return this.handleClosingError(response);
//            }
//            location.reload();
//        } catch (error) {
//            if (error instanceof ConnectionLostError) {
//                throw error;
//            } else {
//                await this.handleClosingControlError();
//            }
//        }
//    },
});
