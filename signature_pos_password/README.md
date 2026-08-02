# POS Password Protection Module

This module adds password protection for critical Point of Sale operations in Odoo 18.

## Features

This module allows you to lock the following POS operations with individual passwords:

1. **Line Discount** - Require password when applying discount on order lines
2. **Delete Order** - Require password when deleting orders
3. **Global Discount** - Require password when applying global discount (requires `pos_discount` module)
4. **Close Session** - Require password when closing POS sessions
5. **Change Sign (+/-)** - Require password when changing quantity sign
6. **Price Change** - Require password when modifying product prices
7. **Refund** - Require password when processing refunds
8. **Cash In/Out** - Require password for cash in/out operations

## Installation

1. Copy the `signature_pos_password` module to your Odoo addons directory
2. Update the apps list in Odoo
3. Install the module from Apps menu

## Configuration

1. Go to **Point of Sale > Configuration > Settings**
2. Select your POS configuration
3. Scroll to the **Password Protection** section
4. For each operation you want to protect:
   - Enable the lock checkbox
   - Set a password in the password field
5. Save the configuration

## Usage

Once configured, when a user tries to perform a locked operation in the POS:

1. A password popup will appear
2. The user must enter the correct password
3. If the password is correct, the operation proceeds
4. If the password is incorrect, an error message is shown and the operation is cancelled

### Password Popup Features

- Auto-focus on password input field when popup opens
- Toggle password visibility with eye icon
- Press ENTER to confirm
- Press ESC or click Cancel to abort
- Error message displayed for incorrect passwords

### Critical Implementation Details

1. **Password Timing**:
   - **Line Discount Lock**: Password is required ONCE when clicking the "%" (discount) button (not for each digit entered)
   - **Price Lock**: Password is required ONCE when clicking the "Price" button (not for each digit entered)
   - **Other Locks**: Password required at the point of action (delete order, close session, refund, etc.)

2. **Password Storage**: Passwords are stored in plain text for simplicity. For production use, consider implementing encryption

3. **Module Independence**: Global discount protection only works if `pos_discount` module is installed

## Dependencies

- `point_of_sale` (required)
- `pos_discount` (optional, for global discount feature)

## Version

- Odoo Version: 18.0
- Module Version: 1.0.0

## Author

Signature

## License

LGPL-3

## Notes

### Security Considerations

- Passwords are stored in plain text in the database
- Passwords are transmitted to the POS frontend for client-side validation
- For higher security environments, consider implementing server-side validation via RPC calls

### Compatibility

- Compatible with Odoo 18 Community and Enterprise editions
- Works with standard POS workflows
- Compatible with pos_discount module (optional)

