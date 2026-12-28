from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    warehouse_ids = fields.Many2many(
        'stock.warehouse', 'stock_warehouse_user_rel', 'user_id', 'warehouse_id',
        string='Allowed Warehouses',
        help="If set, the user only sees stock data of these warehouses.")

    def _get_default_warehouse_id(self):
        user = self[:1] or self.env.user
        allowed = user.sudo().warehouse_ids.filtered(lambda w: w.company_id == self.env.company)
        return allowed[:1] or super()._get_default_warehouse_id()