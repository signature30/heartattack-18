import { CopyButton } from "@web/core/copy_button/copy_button";
import { patch } from "@web/core/utils/patch";
import { browser } from "@web/core/browser/browser";

// Patch the CopyButton component to override onClick
/*patch(CopyButton.prototype, {
    async onClick() {
        let write;
        // Any kind of content can be copied into the clipboard using
        // the appropriate native methods
        if (typeof this.props.content === "string" || this.props.content instanceof String) {
            write = (value) => navigator.clipboard.writeText(value);
            console.log("Copying text to clipboard1:", this.props.content);
        } else {
            write = (value) => navigator.clipboard.write(value);
            console.log("Copying data to clipboard2:", this.props.content);
        }
        try {
            await write(this.props.content);
        } catch (error) {
            return browser.console.warn(error);
        }
        this.showTooltip();
    }
});*/

patch(CopyButton.prototype, {
    async onClick() {
        let write;
        if (typeof this.props.content === "string" || this.props.content instanceof String) {
            console.log("Copying text to clipboard1:", this.props.content);
            if (navigator.clipboard) {
                write = (value) => navigator.clipboard.writeText(value);
            } else {
                // Fallback for non-secure contexts
                write = (value) => {
                    const textarea = document.createElement("textarea");
                    textarea.value = value;
                    document.body.appendChild(textarea);
                    textarea.select();
                    try {
                        document.execCommand("copy");
                        console.log("Fallback copy successful");
                    } catch (err) {
                        console.error("Fallback copy failed:", err);
                        this.env.services.notification.add("Unable to copy to clipboard. Please copy manually.", {
                            type: "warning",
                            title: "Copy Failed",
                        });
                        return Promise.reject(err);
                    } finally {
                        document.body.removeChild(textarea);
                    }
                    return Promise.resolve();
                };
            }
        } else {
            console.log("Copying data to clipboard2:", this.props.content);
            if (navigator.clipboard) {
                write = (value) => navigator.clipboard.write(value);
            } else {
                console.error("Clipboard API unavailable for non-text content");
                this.env.services.notification.add("Clipboard API unavailable. Please use a secure context (HTTPS).", {
                    type: "warning",
                    title: "Copy Failed",
                });
                return Promise.reject(new Error("Clipboard API unavailable"));
            }
        }
        try {
            await write(this.props.content);
            this.showTooltip();
        } catch (error) {
            browser.console.warn(error);
        }
    }
});