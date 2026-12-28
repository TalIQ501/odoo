from odoo import models, fields


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    quotation_terms = fields.Html(
        string="Quotation Terms"
    )