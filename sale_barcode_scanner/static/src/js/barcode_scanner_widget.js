/** @odoo-module **/

import { CharField, charField } from "@web/views/fields/char/char_field";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Component, useState, useRef, onWillUnmount } from "@odoo/owl";

export class BarcodeScannerInput extends CharField {
    static template = "sale_barcode_scanner.BarcodeScannerInput";

    setup() {
        super.setup();
        this.notification = useService("notification");
        this.scanner = null;
        this._stream = null;
        this._animFrame = null;
        this._scanCooldown = false;
        this.videoRef = useRef("video");
        onWillUnmount(() => this.stopScanner());
        this.state = useState({ isScanning: false, useNative: false });
    }

    _supportsNativeBarcodeDetector() {
        return "BarcodeDetector" in window;
    }

    async toggleScanner() {
        this.state.isScanning ? await this.stopScanner() : await this.startScanner();
    }

    async startScanner() {
        this.state.isScanning = true;
        await new Promise(r => setTimeout(r, 150));
        try {
            if (this._supportsNativeBarcodeDetector()) {
                this.state.useNative = true;
                await this._startNativeScanner();
            } else {
                this.state.useNative = false;
                await this._startHtml5QrcodeScanner();
            }
        } catch (err) {
            this.notification.add(
                "Could not start camera. Ensure the site is on HTTPS and camera permission is granted.",
                { type: "danger" }
            );
            this.state.isScanning = false;
        }
    }

    async _startNativeScanner() {
        this._stream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: "environment" }
        });

        const video = this.videoRef.el;
        video.srcObject = this._stream;
        video.setAttribute("playsinline", "true");
        video.muted = true;
        await video.play();

        const detector = new BarcodeDetector({
            formats: ["qr_code", "code_128", "code_39", "ean_13", "ean_8", "data_matrix", "upc_a", "upc_e"],
        });

        const scan = async () => {
            if (!this.state.isScanning) return;
            try {
                const barcodes = await detector.detect(video);
                if (barcodes.length > 0) {
                    await this.handleScanSuccess(barcodes[0].rawValue);
                }
            } catch (_) {}
            this._animFrame = requestAnimationFrame(scan);
        };
        this._animFrame = requestAnimationFrame(scan);
    }

    async _startHtml5QrcodeScanner() {
        this.scanner = new Html5Qrcode("odoo_reader");
        await this.scanner.start(
            { facingMode: "environment" },
            { fps: 12, qrbox: { width: 280, height: 280 } },
            (decodedText) => this.handleScanSuccess(decodedText),
            () => {}
        );
    }

    async stopScanner() {
        if (this._animFrame) {
            cancelAnimationFrame(this._animFrame);
            this._animFrame = null;
        }
        if (this._stream) {
            this._stream.getTracks().forEach(t => t.stop());
            this._stream = null;
        }
        if (this.scanner) {
            try { await this.scanner.stop(); } catch (_) {}
            this.scanner = null;
        }
        this._scanCooldown = false;
        this.state.isScanning = false;
    }

    async handleScanSuccess(serial) {
        if (!serial?.trim()) return;
        if (this._scanCooldown) return;

        this._scanCooldown = true;
        setTimeout(() => { this._scanCooldown = false; }, 2000);

        try {
            await this.props.record.update({ scan_field: serial.trim() });
        } catch (e) {
            this.notification.add(
                e.data?.message || e.message || "Serial not found",
                { type: "danger" }
            );
        }
    }
}

export const barcodeScannerInput = {
    ...charField,
    component: BarcodeScannerInput,
};

registry.category("fields").add("barcode_scanner_input", barcodeScannerInput);

export class DeleteAllLinesButton extends Component {
    static template = "sale_barcode_scanner.DeleteAllLinesButton";
    static props = {
        record: Object,
        fieldName: { type: String, optional: true },
        readonly: { type: Boolean, optional: true },
    };

    setup() {
        this.orm = useService("orm");
    }

    get hasLines() {
        const field = this.props.fieldName || "line_ids";
        return (this.props.record.data[field]?.records?.length || 0) > 0;
    }

    async deleteAll() {
        const field = this.props.fieldName || "line_ids";
        const list = this.props.record.data[field];
        const records = list?.records || [];
        const ids = records.map(r => r.resId).filter(id => id > 0);
        if (!ids.length) return;
        const modelName = records[0].resModel;
        await this.orm.unlink(modelName, ids);
        await this.props.record.load();
    }
}

registry.category("view_widgets").add("delete_all_lines_button", {
    component: DeleteAllLinesButton,
});
