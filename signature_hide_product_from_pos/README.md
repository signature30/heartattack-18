# Signature Hide Product from POS

## Overview
This Odoo 18 module allows you to hide specific products from POS sessions. You can configure which products should not be visible in specific POS sessions without removing them from the product catalog.

## Features
- **Flexible Configuration**: Hide products per POS configuration and session
- **Domain Filtering**: Only shows active sessions and POS-available products
- **Validation**: Prevents duplicate configurations for the same session
- **Real-time Application**: Hidden products are immediately filtered from the POS interface
- **Multi-company Support**: Configurations are company-specific

## Installation
1. Copy the `signature_hide_product_from_pos` folder to your Odoo addons directory
2. Update the addons list in Odoo
3. Install the module from Apps menu

## Configuration
1. Go to **Point of Sale > Configuration > Hide Products from POS**
2. Click "Create" to add a new configuration
3. Select:
   - **Point of Sale**: The POS configuration
   - **POS Session**: Active session (only "in progress" sessions are shown)
   - **Products to Hide**: Products that should be hidden (only POS-available products)
4. Save the configuration

## Usage
### Setting up Hidden Products
1. Open a POS session
2. Go to the configuration menu
3. Create a hide configuration for that session
4. Select products to hide
5. The selected products will immediately be hidden from the POS interface

### Features in POS
- Hidden products won't appear in product list
- Hidden products are excluded from search results
- Hidden products cannot be added to orders

### Managing Configurations
- Configurations can be deactivated using the "Active" checkbox
- You can access configurations from the POS Config form (stat button)
- Duplicate product hiding for the same session is prevented

## Technical Details

### Models
- **hide.product.pos**: Main model for storing hide configurations
  - `pos_config_id`: Many2one to pos.config
  - `pos_session_id`: Many2one to pos.session (filtered by config and status)
  - `product_ids`: Many2many to product.product (POS-available products only)
  - `active`: Boolean for enabling/disabling configuration
  - `company_id`: Related field from pos_config_id

### Security
- **POS Users**: Read-only access
- **POS Managers**: Full CRUD access

### JavaScript Components
- **PosStore Extension**: Handles loading and filtering of hidden products
- **ProductScreen Patch**: Filters products display
- **ProductList Patch**: Ensures hidden products don't appear in lists

## Dependencies
- point_of_sale
- product

## License
LGPL-3

## Support
For issues or questions, please contact your system administrator or development team.

## Notes
- Products are hidden per session, not globally
- Hiding configuration only affects the frontend display
- Products remain in the database and can be unhidden at any time
- When a session ends, the configuration remains but won't affect new sessions unless explicitly configured
