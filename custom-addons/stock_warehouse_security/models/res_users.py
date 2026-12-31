from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    warehouse_ids = fields.Many2many(
        'stock.warehouse', 'stock_warehouse_user_rel', 'user_id', 'warehouse_id',
        string='Allowed Warehouses',
        help="If set, the user only sees stock data of these warehouses.")

    def _get_default_warehouse_id(self):
        default = super()._get_default_warehouse_id()
        user = self[:1] or self.env.user
        assigned = user.sudo().warehouse_ids
        if not assigned:
            return default
        allowed = assigned.filtered(lambda w: w.company_id == self.env.company)
        return default if default in allowed else allowed[:1]