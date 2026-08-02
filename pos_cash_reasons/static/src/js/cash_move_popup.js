/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { CashMovePopup } from "@point_of_sale/app/navbar/cash_move_popup/cash_move_popup";
import { useState, useEffect } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

patch(CashMovePopup.prototype, {
    setup() {
        
        this.localState = useState({
            selectedReason: null,
            filteredReasons: [],
        });

        super.setup();
        this._allReasons = this.pos.data.models['pos.cash.model'].getAll() || [];
        this._filterReasons(this.state.type || this.props.type);        

        useEffect(() => {
                this._filterReasons(this.state.type);
            },
            () => [this.state.type]
        );

        const _originalPrepare = this._prepare_try_cash_in_out_payload.bind(this);
        this._prepare_try_cash_in_out_payload = (type, amount, reason, extras) => {
            return _originalPrepare(type, amount, reason, extras);
        };
    },
        
    _filterReasons(type) {
        const moveType = type === "out" ? "out" : "in";
        const currentPosId = this.pos.config.id;
        this.localState.filteredReasons = (this._allReasons || []).filter((r) => {
            const matchType = r.type === moveType;
            const posIds = (r.pos_config_ids || [])
                .map((pos) => pos.id)
                .filter((id) => !!id);
            const matchPos = posIds.includes(currentPosId);
            return matchType && matchPos;
        });
        this.localState.selectedReason = null;
        if (this.state) {
            this.state.reason = "";
        }
    },
    
    get reasonsList() {
        return this.localState.filteredReasons || [];
    },
    
    get filteredDrivers() {
        return this._allDrivers;
    },
        
    isSelected(reason) {
        return this.localState.selectedReason?.name === reason.name;
    },
    
    onSelectReason(reason) {
        // Toggle selection — only one allowed
        if (this.localState.selectedReason?.name === reason.name) {
            this.localState.selectedReason = null;
            this.state.reason = "";
        } else {
            this.localState.selectedReason = reason;
            this.state.reason = reason.name;
        }
    },
});