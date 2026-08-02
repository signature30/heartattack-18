import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";

patch(FormController.prototype, {
    setup() {
        super.setup();
        this.removeOptions = null;

        this.env.services.orm.silent.call(
            "access.management",
            "get_remove_options",
            [[]],
            {
                model: this.props.resModel
            }
        ).then(data => {
            this.removeOptions = data;
        }).catch(error => {
            console.error("Failed to load remove options:", error);
            this.removeOptions = []; // Fallback to empty array
        });
    },

    getStaticActionMenuItems() {
        const items = super.getStaticActionMenuItems();

        // Return early if removeOptions is not loaded yet
        if (!this.removeOptions) {
            return items;
        }

        // Now safely check all options
        if (this.removeOptions.includes('Archive')) {
            delete items.archive;
            delete items.unarchive;
        }

        if (this.removeOptions.includes('Hide Add Properties')) {
            delete items.addPropertyFieldValue;
        }

        if (this.removeOptions.includes('Duplicate')) {
            delete items.duplicate;
        }

        if (this.removeOptions.includes('Export')) {
            delete items.export;
        }

        if (this.removeOptions.includes('Delete')) {
            delete items.delete;
        }

        return items;
    },
});

// List Controller - Same fix
import { ListController } from "@web/views/list/list_controller";

patch(ListController.prototype, {
    setup() {
        super.setup();
        this.removeOptions = null;

        this.env.services.orm.silent.call(
            "access.management",
            "get_remove_options",
            [[]],
            {
                model: this.props.resModel
            }
        ).then(data => {
            this.removeOptions = data;
        }).catch(error => {
            console.error("Failed to load remove options:", error);
            this.removeOptions = []; // Fallback to empty array
        });
    },

    getStaticActionMenuItems() {
        const items = super.getStaticActionMenuItems();

        // Return early if removeOptions is not loaded yet
        if (!this.removeOptions) {
            return items;
        }

        // Now safely check all options
        if (this.removeOptions.includes('Archive')) {
            delete items.archive;
            delete items.unarchive;
        }

        if (this.removeOptions.includes('Duplicate')) {
            delete items.duplicate;
        }

        if (this.removeOptions.includes('Export')) {
            delete items.export;
        }

        if (this.removeOptions.includes('Delete')) {
            delete items.delete;
        }

        return items;
    },
});