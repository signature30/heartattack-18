from odoo import api, SUPERUSER_ID
# from . import wizard
from . import controllers
from . import models


def uninstall_hook(env):
    # env = api.Environment(cr, SUPERUSER_ID, {})
    env['ir.config_parameter'].search([('key','=','uninstall_check')]).unlink()

def post_install_action_dup_hook(env):
    # env = api.Environment(cr, SUPERUSER_ID, {})
    action_data_obj = env['action.data']
    for action in env['ir.actions.actions'].search([]):
        action_data_obj.create({'name':action.name,'action_id':action.id})