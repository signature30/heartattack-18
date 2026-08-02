/** @odoo-module */

import { Component, onMounted, useRef, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";

/**
 * Password popup component for POS operations
 * Prompts user to enter a password before allowing certain actions
 */
export class PasswordPopup extends Component {
    static template = "signature_pos_password.PasswordPopup";
    static components = { Dialog };
    static props = {
        title: { type: String, optional: true },
        body: { type: String, optional: true },
        expectedPassword: String,
        getPayload: Function,
        close: Function,
    };
    static defaultProps = {
        title: "Password Required",
        body: "Please enter the password to continue",
    };

    setup() {
        this.state = useState({
            inputPassword: "",
            maskedPassword: "",
            showPassword: false,
            error: false,
        });
        this.inputRef = useRef("password_input");
        this.cursorPosition = 0;
        onMounted(this.onMounted);
    }

    onMounted() {
        // Focus on password input when popup opens
        setTimeout(() => {
            if (this.inputRef.el) {
                this.inputRef.el.focus();
            }
        }, 100);
    }

    handleInput(ev) {
        const input = ev.target;
        const newValue = input.value;
        const oldValue = this.state.showPassword ? this.state.inputPassword : this.state.maskedPassword;

        // Save cursor position
        const cursorPos = input.selectionStart;

        if (this.state.showPassword) {
            // When password is visible, just update normally
            this.state.inputPassword = newValue;
            this.state.maskedPassword = "•".repeat(newValue.length);
        } else {
            // When password is masked, handle character input
            const lengthDiff = newValue.length - oldValue.length;

            if (lengthDiff > 0) {
                // Characters added
                const addedChars = newValue.substring(cursorPos - lengthDiff, cursorPos);
                this.state.inputPassword =
                    this.state.inputPassword.substring(0, cursorPos - lengthDiff) +
                    addedChars +
                    this.state.inputPassword.substring(cursorPos - lengthDiff);
                this.state.maskedPassword = "•".repeat(this.state.inputPassword.length);
            } else if (lengthDiff < 0) {
                // Characters deleted
                this.state.inputPassword =
                    this.state.inputPassword.substring(0, cursorPos) +
                    this.state.inputPassword.substring(cursorPos - lengthDiff);
                this.state.maskedPassword = "•".repeat(this.state.inputPassword.length);
            }
        }

        // Restore cursor position
        setTimeout(() => {
            if (input) {
                input.setSelectionRange(cursorPos, cursorPos);
            }
        }, 0);
    }

    togglePasswordVisibility() {
        this.state.showPassword = !this.state.showPassword;
    }

    confirm() {
        // Check if password matches
        if (this.state.inputPassword === this.props.expectedPassword) {
            this.props.getPayload(true);
            this.props.close();
        } else {
            // Show error and clear input
            this.state.error = true;
            this.state.inputPassword = "";
            this.state.maskedPassword = "";
            this.inputRef.el?.focus();

            // Remove error after 2 seconds
            setTimeout(() => {
                this.state.error = false;
            }, 2000);
        }
    }

    cancel() {
        this.props.getPayload(false);
        this.props.close();
    }

    onKeydown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            ev.stopPropagation();
            this.confirm();
        } else if (ev.key === "Escape") {
            ev.preventDefault();
            ev.stopPropagation();
            this.cancel();
        }
    }
}
