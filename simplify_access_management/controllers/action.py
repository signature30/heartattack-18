from odoo.addons.web.controllers.action import Action
from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.utils import ensure_db

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request
from odoo.tools.translate import _


class ActionInherit(Action):
    
    @http.route('/web/action/run', type='json', auth="user")
    def run(self, action_id, context=None):
        res = super(ActionInherit,self).run(action_id, context=context)
        actions_and_prints = []
        if res:
            for access in request.env['remove.action'].search([('access_management_id.company_ids','in',request.env.company.id),('access_management_id','in',request.env.user.access_management_ids.ids),('model_id.model','=',res.get('res_model'))]):
                actions_and_prints = actions_and_prints + access.mapped('report_action_ids.action_id').ids
                actions_and_prints = actions_and_prints + access.mapped('server_action_ids.action_id').ids
                for view_data in access.view_data_ids:
                    for b_view in res['views']:
                        if b_view[1] == view_data.techname:
                            res['views'].pop(res['views'].index(b_view))
        return res

    @http.route('/web/action/load', type='json', auth="user", readonly=True)
    def load(self, action_id, additional_context=None):
        res = super(ActionInherit, self).load(action_id, additional_context=additional_context)
        if res:
            # Get the cids cookie value
            cids_str = request.httprequest.cookies.get('cids')

            # Get only the PRIMARY company ID (first in the range/list)
            if cids_str:
                first_entry = cids_str.split(',')[0]
                # If hyphenated range, take only the FIRST company: '1-2-3-4' -> 1
                primary_company_id = int(first_entry.split('-')[0])
            else:
                primary_company_id = request.env.company.id

            # Search for removed actions with the primary company
            for view_data in set(request.env['remove.action'].sudo().search([
                ('view_data_ids', '!=', False),
                ('access_management_id.company_ids', 'in', primary_company_id),
                ('access_management_id', 'in', request.env.user.access_management_ids.ids),
                ('model_id.model', '=', res.get('res_model'))
            ]).mapped('view_data_ids.techname')):
                for views_data_list in res.get('views'):
                    if view_data == views_data_list[1]:
                        res['views'].pop(res['views'].index(views_data_list))

            if 'views' in res.keys() and not len(res.get('views')):
                raise UserError(
                    _("You don't have the permission to access any views. Please contact to administrator."))

        return res
    

class HomeInherit(Home):

    @http.route()
    def web_client(self, s_action=None, **kw):
        ensure_db()
        request.env['ir.ui.view'].invalidate_model()
        request.env['ir.qweb'].invalidate_model()
        request.env['ir.actions.actions'].invalidate_model()
        user = request.env.user.browse(request.session.uid)
        if len(user.company_ids) > 1:
            request.env['ir.ui.menu'].invalidate_model()
        if not kw.get('debug') or kw.get('debug') != "0":
            # Get the cids cookie value
            cids_str = request.httprequest.cookies.get('cids')

            # Get only the PRIMARY company ID (first in the range/list)
            if cids_str:
                first_entry = cids_str.split(',')[0]
                # If hyphenated range, take only the FIRST company: '1-2' -> 1
                primary_company_id = int(first_entry.split('-')[0])
            else:
                primary_company_id = request.env.company.id

            # Search for access management using the primary company
            access_management = request.env['access.management'].sudo().search([
                ('active', '=', True),
                ('company_ids', 'in', primary_company_id),
                ('disable_debug_mode', '=', True),
                ('user_ids', 'in', user.id)
            ], limit=1)

            if access_management.id:
                return request.redirect('/web?debug=0')

        return super().web_client(s_action=s_action, **kw)