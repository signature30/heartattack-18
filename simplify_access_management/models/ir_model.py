# -*- coding: utf-8 -*-

from odoo import fields, models


class ir_model(models.Model):
    _inherit = 'ir.model'

    abstract = fields.Boolean('Abstract', readonly=True)

    def name_get(self):
        res = super().name_get()
        if self._context.get('is_access_rights'):
            res = []
            for model in self:
                res.append((model.id, "{} ({})".format(model.name, model.model)))
        return res


class IrModelField(models.Model):
    _inherit = 'ir.model.fields'

    def name_get(self):
        res = super().name_get()
        if self._context.get('is_access_rights'):
            res = []
            for field in self:
                res.append((field.id, "{} => {} ({})".format(field.field_description, field.name, field.model_id.model)))
        return res


class ir_module_module(models.Model):
    _inherit = 'ir.module.module'

    def _button_immediate_function(self, function):
        res = super(ir_module_module, self)._button_immediate_function(function)
        if function.__name__ in ['button_install', 'button_upgrade']:
            for record in self.env['ir.model'].search([]):
                # Skip if model name is 'Email Thread' (as per original logic)
                if record.name == 'Email Thread':
                    continue

                # Check if model exists in registry before accessing it
                if record.model not in self.env.registry:
                    continue

                try:
                    # Set abstract field only if model is accessible
                    record.abstract = self.env[record.model]._abstract
                except (KeyError, AttributeError):
                    # Skip models that can't be accessed or don't have _abstract
                    continue

        return res
