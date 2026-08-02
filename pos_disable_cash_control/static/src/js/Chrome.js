odoo.define('pos_disable_cash_control.Chrome', function (require) {
    'use strict';

    const Chrome = require('point_of_sale.Chrome');
    const Registries = require('point_of_sale.Registries');

    const CashChrome = (Chrome) =>
        class extends Chrome {
            shouldShowCashControl() {
                return !this.env.pos.config.enable_cash_control && this.env.pos.config.cash_control && this.env.pos.pos_session.state == 'opening_control';
            }
        };

    Registries.Component.extend(Chrome, CashChrome);

    return Chrome;
});
