/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async processServerData() {
        await super.processServerData(...arguments);

        // Get hidden product configurations from loaded data
        const hideProductModel = this.models?.['hide.product.pos'];

        if (hideProductModel) {
            const configs = hideProductModel.getAll();

            // Extract product IDs from all active configurations
            const productIds = [];
            for (const config of configs) {
                if (config.active && config.product_ids && Array.isArray(config.product_ids)) {
                    config.product_ids.forEach(pid => {
                        const id = typeof pid === 'object' ? pid.id : pid;
                        productIds.push(id);
                    });
                }
            }

            // Remove duplicates and set as a Set
            if (productIds.length > 0) {
                this.hiddenProductIds = new Set(productIds);

                // Note: Products are already filtered server-side during load
                // This hiddenProductIds set is mainly for reference and refresh operations
                console.log(`POS initialized with ${this.hiddenProductIds.size} hidden products`);
            }
        }
    },

    /**
     * Refresh hidden products from the server
     * This allows updating hidden products without refreshing the page
     */
    async refreshHiddenProducts() {
        try {
            const productIds = await this.data.call(
                'pos.session',
                'get_hidden_product_ids',
                [this.session.id]
            );

            // Store the new hidden product IDs
            const newHiddenIds = new Set(productIds || []);
            const oldHiddenIds = this.hiddenProductIds || new Set();

            // Find products that were removed from hide list (should be shown again)
            const productsToShow = [...oldHiddenIds].filter(id => !newHiddenIds.has(id));

            // Find products that were added to hide list (should be hidden)
            const productsToHide = [...newHiddenIds].filter(id => !oldHiddenIds.has(id));

            let hiddenCount = 0;
            let shownCount = 0;

            // Remove newly hidden products from POS
            for (const productId of productsToHide) {
                const product = this.models['product.product'].get(productId);
                if (product) {
                    product.delete();
                    hiddenCount++;
                }
            }

            // For products to show again, we need to reload the POS
            // Because properly reloading products with all dependencies is complex
            if (productsToShow.length > 0) {
                shownCount = productsToShow.length;
            }

            // Update the hiddenProductIds Set
            this.hiddenProductIds = newHiddenIds;

            // Build notification message
            const messages = [];
            if (hiddenCount > 0) messages.push(`${hiddenCount} hidden`);
            if (shownCount > 0) {
                messages.push(`${shownCount} to show - please reload POS`);
            }

            const message = messages.length > 0
                ? `Products refreshed: ${messages.join(', ')}`
                : 'Products refreshed (no changes)';

            this.notification.add(message, {
                type: shownCount > 0 ? 'warning' : 'success',
            });

            return true;
        } catch (error) {
            console.error('Failed to refresh hidden products:', error);
            this.notification.add('Failed to refresh hidden products', {
                type: 'danger',
            });
            return false;
        }
    },
});
