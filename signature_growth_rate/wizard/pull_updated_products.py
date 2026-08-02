from odoo import _, api, fields, models


class PullUpdatedProducts(models.TransientModel):
    _name = 'pull.updated.products'
    _description = 'Pull Updated Products'


    def pull_updated_products(self):
        growth_products = self.env['growth.rate'].search([])
        growth_products = growth_products.mapped(lambda x: x.product_id.id)
        
        product_ids = self.env['product.product'].search([
            ('id', 'not in', growth_products),
            ('apply_growth_rate', '=', True)
        ])

        for product in product_ids:
            growth_rate = self.env['growth.rate'].create({
                'product_id': product.id,
                'rate': 0.0,  # Default rate, can be adjusted later
            })
        # refresh the view to show the newly created growth rates
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
            

    
