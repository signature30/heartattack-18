# Internal Transfer Management

![DIGITS Logo](static/description/digits_logo.png)

**Version:** 18.0.1.4

## Overview
The Internal Transfer Management module is a comprehensive cash management solution designed for modern businesses using Odoo 18. It provides a streamlined way to manage transfers between bank and cash accounts with advanced features like multi-step approvals and automated reconciliation.

## Key Features

### Internal Transfers
- **Smart Inter-Account Transfers**: Easily transfer funds between bank and cash accounts
- **Automated Balance Validation**: System checks for sufficient balance before processing transfers
- **Real-Time Balance Checking**: Verify account balances in real-time
- **Multi-Step Approval Process**: Configure one-step or two-step approval workflows
- **Automatic Reconciliation**: Automatic journal entries creation and reconciliation
- **Transfer Tracking and History**: Complete audit trail of all transfers

### Bank Management
- **Bank Account Management**: Centralized management of all bank accounts
- **Real-Time Balance Monitoring**: Monitor account balances in real-time
- **Transaction Validation**: Validate transactions before processing
- **Multi-Currency Support**: Support for transactions in multiple currencies
- **Statement Reconciliation**: Easily reconcile bank statements

### Security & Control
- **Multi-Level Approvals**: Configure approval workflows based on your needs
- **Audit Trails**: Complete history of all transfers and changes
- **Access Control**: Role-based access control for transfer operations
- **Transaction Limits**: Set limits for transfer amounts
- **Validation Rules**: Implement custom validation rules

## Technical Features
- **Advanced Balance Validation**: Ensures sufficient funds before transfers
- **Real-Time Transaction Processing**: Immediate processing of transfers
- **Automated Sequence Generation**: Automatic reference number generation
- **Smart Date Handling**: Intelligent date management for transfers
- **Enhanced Error Handling**: Clear error messages with actual values
- **Performance Optimized Queries**: Fast and efficient database operations

## Installation
1. Download the module
2. Extract the module to your Odoo addons path
3. Update the module list in Odoo
4. Install the module from the Apps menu

## Configuration
1. Go to **Accounting > Configuration > Settings**
2. Under **Internal Transfer Settings**, configure:
   - **Internal Transfer Steps**: Choose between one-step or two-step approval process
   - **Skip Balance Check**: Enable/disable balance validation before transfers
3. Make sure you have configured the **Internal Transfer Account** in company settings

## Usage

### Creating an Internal Transfer
1. Navigate to **Accounting > Operations > Internal Transfers**
2. Click **Create** to create a new transfer
3. Fill in the required information:
   - **Date**: The date of the transfer
   - **From Journal**: Source journal (bank or cash account)
   - **To Journal**: Destination journal (bank or cash account)
   - **Amount**: Transfer amount
   - **Notes**: Any additional information about the transfer
4. Click **Post Transfer** to process the transfer

### One-Step vs Two-Step Process
- **One-Step Process**: Both outbound and inbound payments are processed simultaneously
- **Two-Step Process**: Outbound payment is processed first, then inbound payment needs separate confirmation

### Viewing Transfer Status
- **Draft**: Transfer is created but not processed
- **Posted**: Transfer is processed and payments are created
- **Cancelled**: Transfer is cancelled

### Reconciliation Status
The system shows warning messages when reconciliation is pending:
- "Waiting reconcile from Send payment account"
- "Waiting reconcile from receive payment account"

## Technical Information
- **Dependencies**: base, account, web, mail
- **Author**: Digital Integrated Transformation Solutions (DigitsCode)
- **Website**: https://www.digitscode.com

## Support
For any questions or support, please contact:
- **Email**: support@digitscode.com
- **Website**: https://www.digitscode.com

## Contact Information

**DIGITS - Digital Integrated Transformation Solutions**

- **Email:** info@digitscode.com
- **Website:** [www.digitscode.com](https://www.digitscode.com)

© 2025 DIGITS. All Rights Reserved.
