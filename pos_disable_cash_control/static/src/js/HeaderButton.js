odoo.define('pos_disable_cash_control.HeaderButton', function(require) {
    'use strict';

    const HeaderButton = require('point_of_sale.HeaderButton');
    const { identifyError } = require('point_of_sale.utils');
    const { ConnectionLostError, ConnectionAbortedError } = require('@web/core/network/rpc_service');
    const Registries = require('point_of_sale.Registries');

    const EnableCashHeaderButton = HeaderButton =>
        class extends HeaderButton {
            async onClick() {
//                if (this.env.pos.config.lock_close_session) {
//                    const { confirmed, payload } = await this.showPopup('PasswordInputPopup', {
//                        title: this.env._t('Close Session Lock Password'),
//                        body: this.env._t(
//                            'Please Enter Close Session Lock Password'
//                        ),
//                    })
//                    if(confirmed){
//                        if(payload !== this.env.pos.config.close_session_password ){
//                            this.showPopup('ErrorPopup', {
//                                title: this.env._t('Wrong Password'),
//                                body: this.env._t('Wrong Password.'),
//                            });
//                            return;
//                        }
//                    }
//                    else{
//                        return;
//                    }
//                }

                if(this.env.pos.config.enable_cash_control) {
                    try {
                        this.closeSession();
                    } catch (e) {
                        if (identifyError(e) instanceof ConnectionAbortedError||ConnectionLostError) {
                            this.showPopup('OfflineErrorPopup', {
                                title: this.env._t('Network Error'),
                                body: this.env._t('Please check your internet connection and try again.'),
                            });
                        } else {
                            this.showPopup('ErrorPopup', {
                                title: this.env._t('Unknown Error'),
                                body: this.env._t('An unknown error prevents us from getting closing information.'),
                            });
                        }
                    }
                }
                else{
                    super.onClick();
                }
            }
            async closeSession() {
                if (!this.closeSessionClicked) {
                    this.closeSessionClicked = true;
                    let response;
                    const info = await this.env.pos.getClosePosInfo();
                    if (this.env.pos.config.cash_control) {
                         response = await this.rpc({
                            model: 'pos.session',
                            method: 'post_closing_cash_details',
                            args: [this.env.pos.pos_session.id],
                            kwargs: {
                                counted_cash: info.defaultCashDetails.amount,
                            }
                        })
                        if (!response.successful) {
                            return this.handleClosingError(response);
                        }
                    }
                    await this.rpc({
                        model: 'pos.session',
                        method: 'update_closing_control_state_session',
                        args: [this.env.pos.pos_session.id, ""]
                    })
                    try {
                        const bankPaymentMethodDiffPairs = info.otherPaymentMethods
                            .filter((pm) => pm.type == 'bank')
                            .map((pm) => [pm.id, 0]);
                        response = await this.rpc({
                            model: 'pos.session',
                            method: 'close_session_from_ui',
                            args: [this.env.pos.pos_session.id, bankPaymentMethodDiffPairs],
                            context: this.env.session.user_context,
                        });
                        if (!response.successful) {
                            return this.handleClosingError(response);
                        }
                        window.location = '/web#action=point_of_sale.action_client_pos_menu';
                    } catch (error) {
                        const iError = identifyError(error);
                        if (iError instanceof ConnectionLostError || iError instanceof ConnectionAbortedError) {
                            await this.showPopup('ErrorPopup', {
                                title: this.env._t('Network Error'),
                                body: this.env._t('Cannot close the session when offline.'),
                            });
                        } else {
                            await this.showPopup('ErrorPopup', {
                                title: this.env._t('Closing session error'),
                                body: this.env._t(
                                    'An error has occurred when trying to close the session.\n' +
                                    'You will be redirected to the back-end to manually close the session.')
                            })
                            window.location = '/web#action=point_of_sale.action_client_pos_menu';
                        }
                    }
                    this.closeSessionClicked = false;
                }
            }
            async handleClosingError(response) {
                await this.showPopup('ErrorPopup', {title: 'Error', body: response.message});
                if (response.redirect) {
                    window.location = '/web#action=point_of_sale.action_client_pos_menu';
                }
            }
        }

    Registries.Component.extend(HeaderButton, EnableCashHeaderButton);

    return HeaderButton;

})