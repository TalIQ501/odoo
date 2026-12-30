from odoo import fields, models, tools
from odoo.tools import SQL


class ReportProductAnalysis(models.Model):
    _name = 'report.product.analysis'
    _description = 'Product Sale vs Purchase vs Stock Analysis'
    _auto = False
    _rec_name = 'product_id'
    _order = 'date desc'

    _depends = {
        'sale.order': ['state', 'company_id', 'date_order', 'currency_rate'],
        'sale.order.line': ['order_id', 'product_id', 'product_uom_qty', 'price_subtotal', 'display_type'],
        'purchase.order': ['state', 'company_id', 'date_approve', 'currency_rate'],
        'purchase.order.line': ['order_id', 'product_id', 'product_uom_qty', 'price_subtotal', 'display_type'],
        'stock.quant': ['company_id', 'location_id', 'product_id', 'quantity'],
        'stock.location': ['usage'],
        'product.product': ['product_tmpl_id'],
        'product.template': ['categ_id'],
    }

    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    categ_id = fields.Many2one('product.category', string='Product Category', readonly=True)
    company_id = fields.Many2one('res.company', string='Company', readonly=True)
    date = fields.Date(string='Date', readonly=True)
    sale_qty = fields.Float(string='Sold Qty', readonly=True)
    sale_amount = fields.Float(string='Sales Amount', readonly=True)
    purchase_qty = fields.Float(string='Purchased Qty', readonly=True)
    purchase_amount = fields.Float(string='Purchase Amount', readonly=True)
    stock_qty = fields.Float(string='Stock On Hand', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(SQL("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT row_number() OVER () AS id, q.product_id, pt.categ_id, q.company_id,
                       q.date, q.sale_qty, q.sale_amount, q.purchase_qty,
                       q.purchase_amount, q.stock_qty
                FROM (
                    SELECT sol.product_id, so.company_id, so.date_order::date AS date,
                           sol.product_uom_qty::numeric AS sale_qty,
                           (sol.price_subtotal / COALESCE(NULLIF(so.currency_rate, 0), 1))::numeric AS sale_amount,
                           0::numeric AS purchase_qty, 0::numeric AS purchase_amount, 0::numeric AS stock_qty
                      FROM sale_order_line sol
                      JOIN sale_order so ON so.id = sol.order_id
                     WHERE so.state = 'sale' AND sol.display_type IS NULL AND sol.product_id IS NOT NULL
                    UNION ALL
                    SELECT pol.product_id, po.company_id, po.date_approve::date,
                           0, 0,
                           pol.product_uom_qty::numeric,
                           (pol.price_subtotal / COALESCE(NULLIF(po.currency_rate, 0), 1))::numeric,
                           0
                      FROM purchase_order_line pol
                      JOIN purchase_order po ON po.id = pol.order_id
                     WHERE po.state = 'purchase' AND pol.display_type IS NULL AND pol.product_id IS NOT NULL
                    UNION ALL
                    SELECT sq.product_id, sq.company_id, NULL::date, 0, 0, 0, 0, sq.quantity::numeric
                      FROM stock_quant sq
                      JOIN stock_location sl ON sl.id = sq.location_id
                     WHERE sl.usage = 'internal'
                ) q
                JOIN product_product pp ON pp.id = q.product_id
                JOIN product_template pt ON pt.id = pp.product_tmpl_id
            )
        """, SQL.identifier(self._table)))