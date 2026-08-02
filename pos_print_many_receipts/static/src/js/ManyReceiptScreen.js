/** @odoo-module **/

import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { patch } from "@web/core/utils/patch";

patch(ReceiptScreen.prototype, {
    async _printWeb() {
        console.log('KKKKKKKKKKKKKKKK')
        try {
            const config = this.pos.config;
            if (config.allow_print_receipt_per_order) {
                for (let i = 0; i < config.number_receipt_printing; i++) {
                    console.log('..')
                    window.print();
                }
                const printBtn = document.querySelector('div.button.print');
                if (printBtn) {
                    printBtn.style.display = "none";
                }
            } else {
                await super._printWeb();
            }
            return true;
        } catch (_err) {
            await this.showPopup("ErrorPopup", {
                title: this.env._t("Printing is not supported on some browsers"),
                body: this.env._t(
                    "Printing is not supported on some browsers due to no default printing protocol being available. It is possible to print your tickets by making use of an IoT Box."
                ),
            });
            return false;
        }
    },
});


// odoo.define('pos_print_many_receipts.ManyReceiptScreen', function(require) {
// 	'use strict';

// 	const ReceiptScreen = require('point_of_sale.ReceiptScreen');
// 	const Registries = require('point_of_sale.Registries');
// 	const { useRef } = owl;

//     const ManyReceiptScreen = (ReceiptScreen) =>
//         class extends ReceiptScreen {
//             setup() {
//                 super.setup();
//             }
//             async _printWeb() {
//                 try {
//                     if(this.env.pos.config.allow_print_receipt_per_order){
//                         for(var i = 0 ; i < this.env.pos.config.number_receipt_printing ; i++){
//                             window.print();
//                         }
//                         $('div.button.print').hide();
//                     }else{
//                         await super._printWeb();
//                     }

//                     return true;
//                 } catch (_err) {
//                     await this.showPopup('ErrorPopup', {
//                         title: this.env._t('Printing is not supported on some browsers'),
//                         body: this.env._t(
//                             'Printing is not supported on some browsers due to no default printing protocol ' +
//                                 'is available. It is possible to print your tickets by making use of an IoT Box.'
//                         ),
//                     });
//                     return false;
//                 }
//             }
// 		}

// 	Registries.Component.extend(ReceiptScreen, ManyReceiptScreen);
// 	return ReceiptScreen;


// });

