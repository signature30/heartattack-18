/** @odoo-module **/

import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";;
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";


// Optional: standalone component (if you still want it elsewhere)
export class SalespersonButton extends Component {
    static template = "pw_pos_salesperson.SalespersonButton";

    setup() {
        super.setup();
        this.pos = usePos();
        this.popup = this.env.services.popup;
    }

    async onClick() {
        const order = this.pos.get_order();
        const selectedLine = order.get_selected_orderline();
        await this.updateSalespersonForLines(selectedLine ? [selectedLine] : order.get_orderlines());
    }

    async updateSalespersonForLines(lines) {
        for (const line of lines) {
            await this.updateSalesperson(line);
        }
    }

    async updateSalesperson(line) {
        const selectionList = [{ id: false, label: _t('None'), item: { id: false, name: _t('None') } }];

        for (const sales_person_id in this.pos.sales_persons_by_id) {
            const salesperson = this.pos.sales_persons_by_id[sales_person_id];
            selectionList.push({
                id: sales_person_id,
                label: salesperson.name,
                item: salesperson,
            });
        }

        const { confirmed, payload: selectedSalesperson } = await this.popup.add(SelectionPopup, {
            title: _t('Select Salesperson'),
            list: selectionList,
        });

        if (!confirmed) return;

        if (selectedSalesperson.id) {
            line.set_line_salesperson(selectedSalesperson);
        } else {
            line.remove_sale_person?.();
        }
    }
}

// ------------------------------
// Patch ControlButtons to call the function from XML
// ------------------------------
patch(ControlButtons.prototype, {

    async onSalespersonClick() {
        const order = this.pos.get_order();
        if (!order) return;

        const selectedLine = order.get_selected_orderline();
        var self = this;
        const updateSalesperson = async (line) => {
            const selectionList = [{ id: false, label: _t('None'), item: { id: false, name: _t('None') } }];
                        
//            this.pos.session._sale_person_ids.forEach(sales_person_id => {

            self.pos.config.sale_person_ids.forEach(sales_person_id => {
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
        } else {
            for (const line of order.get_orderlines()) {
                await updateSalesperson(line);
            }
        }
    },
});

// ------------------------------
// Optional: Patch ProductScreen to show your button in controlButtons array
// ------------------------------
patch(ProductScreen.prototype, {
    onMounted() {
        this._super?.(...arguments);
        this.controlButtons = this.controlButtons || [];
        this.controlButtons.push({
            component: SalespersonButton,
            condition: () => this.pos.config.allow_salesperson,
        });
    },
});
