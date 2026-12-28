from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    warehouse_ids = fields.Many2many(
        'stock.warehouse', 'stock_warehouse_user_rel', 'user_id', 'warehouse_id',
        string='Allowed Warehouses',
        help="If set, the user only sees stock data of these warehouses.")