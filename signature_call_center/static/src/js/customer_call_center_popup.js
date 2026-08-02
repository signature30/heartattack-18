/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";
import { CustomerFormPopup } from "./customer_form_popup";

export class CustomerCallCenterPopup extends Component {
    static template = "signature_call_center.CustomerCallCenterPopup";
    static components = { Dialog };
    static props = {
        title: String,
        customers: Array,
        close: Function,
        getPayload: { type: Function, optional: true },
        preselectedCustomerId: { type: Number, optional: true },
        preselectedRouteIndex: { type: Number, optional: true },
        preselectedMobile: { type: String, optional: true },
        deliveryOrderType: { type: String, optional: true },
        confirmButtonText: { type: String, optional: true },
    };

    setup() {
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");

        const order = this.pos.get_order();
        const storedCustomerId = order && order.cc_popup_customer_id ? order.cc_popup_customer_id : null;
        const storedRouteIndex =
            order && order.cc_popup_selected_route_index ? order.cc_popup_selected_route_index : null;
        const storedMobilesRaw =
            order && Array.isArray(order.cc_popup_selected_mobiles)
                ? order.cc_popup_selected_mobiles
                : [];

        const selectedCustomerId = storedCustomerId || this.props.preselectedCustomerId || null;
        const initialMobiles = [...storedMobilesRaw];
        let initialSelectedMobile = null;
        if (initialMobiles.length === 1) {
            initialSelectedMobile = initialMobiles[0];
        } else if (initialMobiles.length > 1) {
            initialSelectedMobile = initialMobiles.join(" / ");
        }

        this.state = useState({
            searchTerm: "",
            selectedCustomerId,
            orderNote: "",
            customers: [...this.props.customers],
            selectedRouteIndex: storedRouteIndex || null,
            selectedMobile: initialSelectedMobile,
            selectedMobiles: initialMobiles,
            targetPosName: "",
            paymentMethod: (order && order.cc_popup_payment_method) || "cash",
        });
        // Plain instance property (NOT reactive state) to avoid OWL Proxy issues
        this._targetPosPricelistId = null;
        this._targetPosNamePromise = null;
        // Non-reactive payment method store — avoids OWL state timing issues
        this._paymentMethod = (order && order.cc_popup_payment_method) || "cash";
        if (this.state.selectedCustomerId) {
            this.autoSelectRoute();
            this.autoSelectMobile();
            this._targetPosNamePromise = this.updateTargetPosName();
        }
    }
    
    get filteredCustomers() {
        const searchTerm = this.state.searchTerm.toLowerCase();
        if (!searchTerm) {
            return this.state.customers;
        }

        return this.state.customers.filter(customer => {
            const name = (customer.customer_name || "").toLowerCase();
            const mobile = (customer.mobile || "").toLowerCase();
            const mobile2 = (customer.mobile2 || "").toLowerCase();
            const area2 = (customer.area2_name || "").toLowerCase();
            return (
                name.includes(searchTerm) ||
                mobile.includes(searchTerm) ||
                mobile2.includes(searchTerm) ||
                area2.includes(searchTerm)
            );
        });
    }
    
    selectCustomer(customerId) {
        this.state.selectedCustomerId = customerId;
        this.state.selectedRouteIndex = null;
        this.state.selectedMobile = null;
        this.state.selectedMobiles = [];
        this.autoSelectRoute();
        this.autoSelectMobile();
        this._targetPosNamePromise = this.updateTargetPosName();
        this.saveSelectionToOrder();
    }
    
    isSelected(customerId) {
        return this.state.selectedCustomerId === customerId;
    }
    
    get selectedCustomer() {
        if (!this.state.selectedCustomerId) {
            return null;
        }
        return this.state.customers.find((c) => c.id === this.state.selectedCustomerId) || null;
    }

    selectPaymentMethod(method) {
        this._paymentMethod = method;
        this.state.paymentMethod = method;
        this.saveSelectionToOrder();
    }

    saveSelectionToOrder() {
        const order = this.pos && this.pos.get_order ? this.pos.get_order() : null;
        if (!order) {
            return;
        }
        order.cc_popup_customer_id = this.state.selectedCustomerId || null;
        order.cc_popup_selected_route_index = this.state.selectedRouteIndex || null;
        order.cc_popup_selected_mobiles = this.state.selectedMobiles
            ? [...this.state.selectedMobiles]
            : [];
        const pm = this._paymentMethod || this.state.paymentMethod || "cash";
        order.cc_popup_payment_method = pm;
        order.payment_method = pm;
    }

    autoSelectMobile() {
        if (this.state.selectedMobiles && this.state.selectedMobiles.length) {
            return;
        }
        const customer = this.selectedCustomer;
        if (!customer) {
            return;
        }
        const mobiles = [];
        if (customer.mobile) {
            mobiles.push(customer.mobile);
        }
        if (customer.mobile2) {
            mobiles.push(customer.mobile2);
        }
        if (mobiles.length === 1 && !this.state.selectedMobile) {
            this.state.selectedMobile = mobiles[0];
            this.state.selectedMobiles = [mobiles[0]];
        }
    }

    autoSelectRoute() {
        if (this.state.selectedRouteIndex) {
            return;
        }
        const customer = this.selectedCustomer;
        if (!customer) {
            return;
        }
        const deliveryOrderType = this.props.deliveryOrderType || null;
        if (!deliveryOrderType) {
            return;
        }
        if (deliveryOrderType === "home_delivery") {
            const address1 = (customer.address || "").trim();
            const address2 = (customer.address2 || "").trim();
            const choices = [];
            if (address1) {
                choices.push(1);
            }
            if (address2) {
                choices.push(2);
            }
            if (choices.length === 1) {
                this.state.selectedRouteIndex = choices[0];
            }
        } else if (deliveryOrderType === "pickup") {
            const area1 = (customer.area_name || "").trim();
            let area2Name = "";
            if (customer.area2_name) {
                area2Name = customer.area2_name;
            } else if (customer.area2_id && Array.isArray(customer.area2_id) && customer.area2_id[1]) {
                area2Name = customer.area2_id[1];
            }
            const choices = [];
            if (area1) {
                choices.push(1);
            }
            if (area2Name.trim()) {
                choices.push(2);
            }
            if (choices.length === 1) {
                this.state.selectedRouteIndex = choices[0];
            }
        }
    }

    hasTwoRoutes(customer) {
        if (!customer) {
            return false;
        }
        const hasRoute1 = !!customer.area_id;
        const hasRoute2 = !!customer.area2_id;
        return hasRoute1 && hasRoute2;
    }

    get showAddressSelection() {
        const customer = this.selectedCustomer;
        if (!customer) {
            return false;
        }
        if (this.props.deliveryOrderType !== "home_delivery") {
            return false;
        }
        const hasRoute1 = !!customer.area_id;
        const hasRoute2 = !!customer.area2_id;
        return hasRoute1 || hasRoute2;
    }

    get showAreaSelection() {
        const customer = this.selectedCustomer;
        if (!customer) {
            return false;
        }
        if (this.props.deliveryOrderType !== "pickup") {
            return false;
        }
        const hasRoute1 = !!customer.area_id;
        const hasRoute2 = !!customer.area2_id;
        return hasRoute1 || hasRoute2;
    }

    selectRoute(index) {
        this.state.selectedRouteIndex = index;
        this._targetPosNamePromise = this.updateTargetPosName();
        this.saveSelectionToOrder();
    }

    toggleMobile(index) {
        const customer = this.selectedCustomer;
        if (!customer) {
            return;
        }
        const mobiles = [];
        if (customer.mobile) {
            mobiles.push(customer.mobile);
        }
        if (customer.mobile2) {
            mobiles.push(customer.mobile2);
        }
        const value = index === 1 ? (customer.mobile || null) : (customer.mobile2 || null);
        if (!value) {
            return;
        }
        const current = this.state.selectedMobiles || [];
        const exists = current.includes(value);
        let next = [];
        if (exists) {
            next = current.filter((m) => m !== value);
        } else {
            next = [...current, value];
        }
        this.state.selectedMobiles = next;
        if (next.length === 0) {
            this.state.selectedMobile = null;
        } else if (next.length === 1) {
            this.state.selectedMobile = next[0];
        } else {
            this.state.selectedMobile = next.join(" / ");
        }
        this.saveSelectionToOrder();
    }

    async updateTargetPosName() {
        const customer = this.selectedCustomer;
        if (!customer) {
            this.state.targetPosName = "";
            this._targetPosPricelistId = null;
            return;
        }
        const deliveryOrderType = this.props.deliveryOrderType || null;
        if (!deliveryOrderType) {
            this.state.targetPosName = "";
            this._targetPosPricelistId = null;
            return;
        }
        const routeIndex = this.state.selectedRouteIndex || 1;
        const areaField = routeIndex === 2 ? customer.area2_id : customer.area_id;
        const areaId = Array.isArray(areaField) ? areaField[0] : areaField || false;
        if (!areaId) {
            this.state.targetPosName = "";
            this._targetPosPricelistId = null;
            return;
        }
        const fields =
            deliveryOrderType === "pickup"
                ? ["pickup_pos_config_id", "pos_config_id"]
                : ["pos_config_id"];
        try {
            const areas = await this.pos.data.searchRead("customer.area", [["id", "=", areaId]], fields);
            if (!areas || !areas.length) {
                this.state.targetPosName = "";
                this._targetPosPricelistId = null;
                return;
            }
            const area = areas[0];
            let configField = null;
            if (deliveryOrderType === "pickup") {
                configField = area.pickup_pos_config_id || area.pos_config_id || null;
            } else {
                configField = area.pos_config_id || null;
            }
            if (!configField) {
                this.state.targetPosName = "";
                this._targetPosPricelistId = null;
                return;
            }
            const configId = Array.isArray(configField) ? configField[0] : configField;
            const configs = await this.pos.data.searchRead(
                "pos.config",
                [["id", "=", configId]],
                ["id", "name", "pricelist_id"]
            );
            if (configs && configs.length) {
                this.state.targetPosName = configs[0].name || "";
                const plField = configs[0].pricelist_id;
                let pricelistId = null;
                if (plField) {
                    if (typeof plField === 'number') {
                        pricelistId = plField;
                    } else if (Array.isArray(plField)) {
                        pricelistId = plField[0];
                    } else if (typeof plField === 'object' && plField.id) {
                        pricelistId = plField.id;
                    }
                }
                this._targetPosPricelistId = pricelistId;
            } else {
                this.state.targetPosName = "";
                this._targetPosPricelistId = null;
            }
        } catch (error) {
            this.state.targetPosName = "";
            this._targetPosPricelistId = null;
        }
    }

    async confirm() {
        if (!this.state.selectedCustomerId) {
            return;
        }
        // Ensure the async target POS name/pricelist fetch has completed
        if (this._targetPosNamePromise) {
            await this._targetPosNamePromise;
        }
        const customer = this.selectedCustomer;
        if (!customer) {
            return;
        }
        const mobiles = [];
        if (customer.mobile) {
            mobiles.push(customer.mobile);
        }
        if (customer.mobile2) {
            mobiles.push(customer.mobile2);
        }
        if (mobiles.length === 1 && (!this.state.selectedMobiles || this.state.selectedMobiles.length === 0)) {
            this.state.selectedMobiles = [mobiles[0]];
            this.state.selectedMobile = mobiles[0];
        }
        if (mobiles.length > 0 && (!this.state.selectedMobiles || this.state.selectedMobiles.length === 0)) {
            if (this.notification) {
                this.notification.add(_t("Please select at least one mobile number"), { type: "danger" });
            }
            return;
        }
        const deliveryOrderType = this.props.deliveryOrderType || null;
        let routeIndex = 1;
        if (customer && deliveryOrderType && this.hasTwoRoutes(customer)) {
            if (!this.state.selectedRouteIndex) {
                if (this.notification) {
                    const message =
                        deliveryOrderType === "pickup"
                            ? _t("Please select an area")
                            : _t("Please select an address");
                    this.notification.add(message, { type: "danger" });
                }
                return;
            }
            routeIndex = this.state.selectedRouteIndex;
        }
        if (this.props.getPayload) {
            const selectedMobilesValue = this.state.selectedMobiles || [];
            const paymentMethod = this._paymentMethod || this.state.paymentMethod || "cash";
            this.saveSelectionToOrder();
            this.props.getPayload({
                customerId: this.state.selectedCustomerId,
                orderNote: this.state.orderNote,
                routeIndex: routeIndex,
                selectedMobile: this.state.selectedMobile,
                selectedMobiles: selectedMobilesValue,
                targetPricelistId: this._targetPosPricelistId || null,
                paymentMethod,
            });
        }
        this.props.close();
    }

    cancel() {
        this.props.close();
    }
    
    updateSearch(ev) {
        this.state.searchTerm = ev.target.value;
    }

    updateNote(ev) {
        this.state.orderNote = ev.target.value;
    }

    async openOrderNotePopup() {
        try {
            const selectedNote = this.state.orderNote || "";
            let buttons = [];
            if (this.pos.models && this.pos.models["pos.note"] && this.pos.models["pos.note"].getAll) {
                const notes = this.pos.models["pos.note"].getAll() || [];
                buttons = notes.map((note) => ({
                    label: note.name,
                    isSelected: selectedNote.split("\n").includes(note.name),
                }));
            }

            const payload = await makeAwaitable(this.dialog, TextInputPopup, {
                title: _t("Add Order Note"),
                buttons,
                rows: 4,
                startingValue: selectedNote,
            });

            if (typeof payload === "string") {
                this.state.orderNote = payload;
                const order = this.pos && this.pos.get_order ? this.pos.get_order() : null;
                if (order) {
                    order.call_center_order_note = payload;
                    order.general_note = payload;
                }
            }
        } catch (error) {
            if (this.notification) {
                this.notification.add(error.message || _t("Failed to set order note."), {
                    type: "danger",
                });
            }
        }
    }

    async createCustomer() {
        try {
            const areas = await this.pos.data.searchRead('customer.area', [], ['id', 'name']);

            const result = await makeAwaitable(this.dialog, CustomerFormPopup, {
                title: _t("Create Customer"),
                areas: areas || [],
            });

            if (result && result.customerData) {
                const newCustomerId = await this.pos.data.call(
                    'customer.call.center',
                    'create',
                    [[result.customerData]]
                );

                await this.reloadCustomers();

                let createdCustomer = null;
                if (newCustomerId) {
                    const idValue = Array.isArray(newCustomerId) ? newCustomerId[0] : newCustomerId;
                    createdCustomer = (this.state.customers || []).find(
                        (c) => c.id === idValue
                    );
                }
                if (!createdCustomer) {
                    const data = result.customerData;
                    createdCustomer = (this.state.customers || []).find(
                        (c) =>
                            c.customer_name === data.customer_name &&
                            c.mobile === data.mobile &&
                            c.address === data.address
                    );
                }
                if (!createdCustomer && this.state.customers && this.state.customers.length) {
                    createdCustomer = this.state.customers[this.state.customers.length - 1];
                }
                if (createdCustomer) {
                    const remaining = (this.state.customers || []).filter(
                        (c) => c.id !== createdCustomer.id
                    );
                    this.state.customers = [createdCustomer, ...remaining];
                    if (this.pos.db && Array.isArray(this.pos.db.customer_call_centers)) {
                        const remainingDb = this.pos.db.customer_call_centers.filter(
                            (c) => c.id !== createdCustomer.id
                        );
                        this.pos.db.customer_call_centers = [createdCustomer, ...remainingDb];
                    }
                    this.state.selectedCustomerId = createdCustomer.id;
                    this.state.selectedRouteIndex = null;
                }

                this.notification.add(_t("Customer created successfully."), {
                    type: "success",
                });
            }
        } catch (error) {
            this.notification.add(error.message || _t("Failed to create customer."), {
                type: "danger",
            });
        }
    }

    async editCustomer() {
        if (!this.state.selectedCustomerId) {
            this.notification.add(_t("Please select a customer to edit."), {
                type: "warning",
            });
            return;
        }

        try {
            const customer = this.state.customers.find(c => c.id === this.state.selectedCustomerId);
            if (!customer) return;

            const areas = await this.pos.data.searchRead('customer.area', [], ['id', 'name']);

            const result = await makeAwaitable(this.dialog, CustomerFormPopup, {
                title: _t("Edit Customer"),
                customer: customer,
                areas: areas || [],
            });

            if (result && result.customerData) {
                // Update in backend using ORM write method
                await this.pos.data.call(
                    'customer.call.center',
                    'write',
                    [[result.customerId], result.customerData]
                );

                // Reload customers
                await this.reloadCustomers();

                this.notification.add(_t("Customer updated successfully."), {
                    type: "success",
                });
            }
        } catch (error) {
            this.notification.add(error.message || _t("Failed to update customer."), {
                type: "danger",
            });
        }
    }

    async reloadCustomers() {
        // Reload customer list from backend
        const customerCallCenters = await this.pos.data.searchRead(
            'customer.call.center',
            [],
            [
                'id',
                'customer_name',
                'mobile',
                'mobile2',
                'address',
                'address2',
                'area_id',
                'area2_id',
                'area_name',
            ]
        );

        this.state.customers = customerCallCenters || [];
        // Also update the pos store
        this.pos.db.customer_call_centers = customerCallCenters || [];
    }
}
