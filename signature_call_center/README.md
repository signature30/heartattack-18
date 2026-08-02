# Signature Call Center Module for Odoo 18

## Overview
This module adds call center functionality to Odoo 18 Point of Sale, enabling order transfers between different POS locations and management of customer call center records.

## Features

### 1. Customer Call Center Management
- **Model**: `customer.call.center`
  - Customer name
  - Address
  - Mobile number
  - Area (linked to service areas)
  - Point of Sale assignment
  - Notes

### 2. Service Area Management
- **Model**: `customer.area`
  - Area name
  - Linked Point of Sales
  - Smart domain filtering between areas and POS

### 3. POS Integration

#### Transfer Button (Call Center POS Only)
- Appears only when POS is marked as "Is Call Center"
- Opens customer selection popup with search by name or mobile
- Transfers current order to selected customer's POS
- Creates draft order in target POS session if open

#### Received Orders Button (All POS)
- Available in all Point of Sale configurations
- Shows list of received transferred orders
- Allows loading received orders into current POS
- Automatically populates products and quantities

## Installation

1. Place the module in your Odoo addons directory
2. Update the module list: Settings > Apps > Update Apps List
3. Install the module: Search for "Signature Call Center" and click Install

## Configuration

### 1. Configure POS as Call Center
1. Go to Point of Sale > Configuration > Point of Sale
2. Select your POS configuration
3. In "Call Center Settings" section:
   - Check "Is Call Center" to enable transfer features
   - Select service areas this POS covers

### 2. Create Service Areas
1. Go to Point of Sale > Call Center > Service Areas
2. Create areas and assign Point of Sales to each area

### 3. Add Customer Records
1. Go to Point of Sale > Call Center > Customers
2. Create customer records with:
   - Customer details
   - Service area
   - Target Point of Sale

## Usage

### Transferring Orders (Call Center)
1. Open POS marked as call center
2. Add products to cart
3. Click "Transfer" button
4. Search and select customer
5. Order is sent to customer's assigned POS

### Receiving Orders (Target POS)
1. Open any POS
2. Click "Received Orders" button
3. Select order from list
4. Order loads into POS with all products
5. Complete sale normally

## Technical Details

### Models
- `customer.call.center`: Customer management
- `customer.area`: Service area definitions
- Extended `pos.config`: Call center settings
- Extended `pos.session`: Transfer methods
- Extended `pos.order`: Transfer tracking

### Frontend (OWL Components)
- `TransferButton`: Initiates order transfer
- `ReceivedOrdersButton`: Shows received orders
- `CustomerCallCenterPopup`: Customer selection
- `ReceivedOrdersPopup`: Order selection

### Dependencies
- `point_of_sale`: Core POS module
- `base`: Odoo base module

## Notes
- Sessions must be open to receive transferred orders
- Domain filtering ensures data consistency between areas and POS
- Uses Odoo 18's OWL framework for POS components
- No deprecated attributes (attrs, tree views)
