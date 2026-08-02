/** @odoo-module **/

import { FormRenderer } from "@web/views/form/form_renderer";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { onMounted } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

patch(FormRenderer.prototype, {
    setup() {
        super.setup();
        const orm = useService("orm");

        onMounted(async () => {
            try {

                const modelName = this.props.record?.resModel;

                if (!modelName) {
                    return;
                }


                const result = await orm.call(
                    'access.management',
                    'get_chatter_hide_details',
                    [],
                    { context: { model: modelName } }  // Pass model in context
                );


                // Wait for chatter to render
                setTimeout(() => {

                    const allButtons = document.querySelectorAll('button');

                    // Log chatter buttons
                    allButtons.forEach(btn => {
                        const text = btn.textContent.trim().toLowerCase();
                        const classes = btn.className;
                        if (text.includes('message') || text.includes('note') || text.includes('activit') ||
                            classes.includes('chatter') || classes.includes('Chatter')) {
                        }
                    });

                    // Hide buttons based on result
                    if (result.hide_send_mail === true) {
                        this._hideChatterButtonByText(['send message'], 'Send Message');
                    }
                    if (result.hide_log_notes === true) {
                        this._hideChatterButtonByText(['log note'], 'Log Note');
                    }
                    if (result.hide_schedule_activity === true) {
                        this._hideChatterButtonByText(['activities'], 'Schedule Activity');
                    }
                }, 500);

            } catch (error) {
                console.error("Error in chatter hide logic:", error);
            }
        });
    },

    _hideChatterButtonByText(searchTexts, buttonName) {
        const buttons = document.querySelectorAll('button');
        let found = false;

        buttons.forEach(btn => {
            const text = btn.textContent.trim().toLowerCase();

            for (const searchText of searchTexts) {
                if (text === searchText) {
                    btn.style.display = 'none';
                    setTimeout(() => btn.remove(), 100);
                    found = true;
                    break;
                }
            }
        });


        return found;
    },
});