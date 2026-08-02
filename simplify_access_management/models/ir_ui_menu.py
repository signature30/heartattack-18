import logging
from odoo import models, api
from odoo import tools
from odoo.http import request

LOGGER = logging.getLogger(__name__)

class ir_ui_menu(models.Model):
    _inherit = 'ir.ui.menu'

    # @api.model
    # def _search(self, domain, offset=0, limit=None, order=None):
    #     user = self.env.user
    #     user.invalidate_model()
    #     cids = request.httprequest.cookies.get('cids') and request.httprequest.cookies.get('cids').split(',')[0] or self.env.company.id
    #     hidden_menus = user.sudo().access_management_ids.filtered(lambda line: int(cids) in line.company_ids.ids).mapped('hide_menu_ids')
    #     LOGGER.info("Hidden Menus %s - %s", hidden_menus, user)
    #     if domain and hidden_menus:
    #         domain = ['&', ('id', 'not in', hidden_menus.ids)] + domain
    #     return super(ir_ui_menu, self)._search(domain, offset=offset, limit=limit, order=order)

    def _get_primary_company_id(self):
        """Helper method to extract primary company ID from cids cookie"""
        cids_str = request.httprequest.cookies.get('cids')
        if cids_str:
            first_entry = cids_str.split(',')[0]
            # If hyphenated range, take only the FIRST company: '1-2-3' -> 1
            return int(first_entry.split('-')[0])
        return self.env.company.id

    @api.model
    @tools.ormcache('frozenset(self.env.user.groups_id.ids)', 'debug')
    def _visible_menu_ids(self, debug=False):
        menus_set = super()._visible_menu_ids(debug=debug)
        user = self.env.user
        # user.invalidate_model()
        primary_company_id = self._get_primary_company_id()
        hidden_menus = user.sudo().access_management_ids.filtered(lambda line: primary_company_id in line.company_ids.ids).mapped('hide_menu_ids')
        LOGGER.info("Hidden Menus %s - %s", hidden_menus, user)
        menus_set = menus_set - set(hidden_menus.ids)
        return menus_set

    @api.returns('self')
    def _filter_visible_menus(self):
        """ Filter `self` to only keep the menu items that should be visible in
            the menu hierarchy of the current user.
            Uses a cache for speeding up the computation.
        """
        visible_ids = self._visible_menu_ids(request.session.debug if request else False)
        user = self.env.user
        # user.invalidate_model()
        primary_company_id = self._get_primary_company_id()
        hidden_menus = user.sudo().access_management_ids.filtered(lambda line: primary_company_id in line.company_ids.ids).mapped('hide_menu_ids')
        LOGGER.info("Hidden Menus %s - %s", hidden_menus, user)
        return self.filtered(lambda menu: menu.id in visible_ids and menu not in hidden_menus)