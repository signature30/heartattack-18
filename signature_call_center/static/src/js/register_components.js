/** @odoo-module **/

import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { TransferButton } from "@signature_call_center/js/transfer_button";
import { ReceivedOrdersButton } from "@signature_call_center/js/received_orders_button";
import { EditOrdersButton } from "@signature_call_center/js/edit_orders_button";
import { DeliveryOrderTypeButton } from "@signature_call_center/js/delivery_order_type_button";
import { TrackOrdersButton } from "@signature_call_center/js/track_orders_button";
import { HoldOrderButton } from "@signature_call_center/js/hold_order_button";
import { SelectCustomerButton } from "@signature_call_center/js/select_customer_button";
import { SelectedCustomerDisplay } from "@signature_call_center/js/selected_customer_display";
import { CustomerCallCenterPopup } from "@signature_call_center/js/customer_call_center_popup";
import { ReceivedOrdersPopup } from "@signature_call_center/js/received_orders_popup";
import { EditOrdersPopup } from "@signature_call_center/js/edit_orders_popup";

ControlButtons.components = {
    ...ControlButtons.components,
    TransferButton,
    ReceivedOrdersButton,
    EditOrdersButton,
    DeliveryOrderTypeButton,
    TrackOrdersButton,
    HoldOrderButton,
    SelectCustomerButton,
    SelectedCustomerDisplay,
};