/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";


patch(Orderline.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialog = useService("dialog");
    },
    /**
     * Handle the clear button click event by sending Backspace key twice to the number buffer.
     * @param {Event} ev - The click event.
     */

    onRemoveSalesperson() {
        const order = this.pos.get_order();
        const selectedLine = order.get_selected_orderline();
        if (selectedLine) {
            selectedLine.remove_line_salesperson();
        }
    },
    async setSalesperson() {
        const order = this.pos.get_order();
        const selectedLine = order.get_selected_orderline();

        const updateSalesperson = async (line) => {
            const selectionList = [{ id: false, label: _t('None'), item: { id: false, name: _t('None') } }];
                        
            this.pos.config.sale_person_ids.forEach(sales_person_id => {
                selectionList.push({
                    id: sales_person_id.id,
                    label: sales_person_id.name,
                    image_url: sales_person_id.image_url,
                    item: sales_person_id,
                });
            });


            let selectedSalesperson  = await makeAwaitable(this.dialog, SelectionPopup, {
                title: _t('Select Salesperson'),
                list: selectionList,
            });


            if (!selectedSalesperson) return;


            if (selectedSalesperson.id) {
                line.set_line_salesperson(selectedSalesperson);
            } else {
                line.remove_sale_person?.();
            }
        };


        if (selectedLine) {
            await updateSalesperson(selectedLine);
        }
    },


});
