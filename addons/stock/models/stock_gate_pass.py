from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

class StockGatePass(models.Model):
    _name = 'stock.gate.pass'
    _description = 'Gate Pass'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    _name_company_uniq = models.Constraint(
        'unique(name, company_id)',
        'The gate pass number must be unique per company'
    )

    name = fields.Char(
        string='Gate Pass No.',
        required=True,
        copy=False,
        readonly=True,
        index='trigram',
        default='New'
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'), 
            ('issued', 'Issued'),
            ('done', 'Done')
        ],
        string='Status', default='draft',
        required=True,
        copy=False,
        tracking=True,
        index=True
    )
    date_issued = fields.Datetime(
        string='Issued On',
        readonly=True,
        copy=False
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True, index=True,
        default=lambda self: self.env.company
    )
    picking_ids = fields.One2many(
        'stock.picking', 'gate_pass_id',
        string='Transfers', readonly=True
    )
    picking_count = fields.Integer(compute='_compute_picking_count')
    note = fields.Text(string='Notes')

    @api.depends('picking_ids')
    def _compute_picking_count(self):
        for gate_pass in self:
            gate_pass.picking_count = len(gate_pass.picking_ids)

    @api.model
    def _get_next_name(self):
        """YYYYMM### numbering: one date range per month, so the counter restarts monthly."""
        today = fields.Date.context_today(self)
        sequence = self.env.ref('stock.seq_stock_gate_pass').sudo()
        if not sequence.date_range_ids.filtered(lambda r: r.date_from <= today <= r.date_to):
            first_day = today.replace(day=1)
            self.env['ir.sequence.date_range'].sudo().create({
                'sequence_id': sequence.id,
                'date_from': first_day,
                'date_to': first_day + relativedelta(months=1, days=-1),
            })
        return sequence.next_by_id(sequence_date=today)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self._get_next_name()
        return super().create(vals_list)

    @api.model
    def name_create(self, name):
        # Quick-create from a many2one must not use the typed text as the number.
        record = self.create({})
        return record.id, record.display_name

    @api.ondelete(at_uninstall=False)
    def _unlink_except_draft(self):
        if any(gate_pass.state != 'draft' for gate_pass in self):
            raise UserError(self.env._("Only draft gate passes can be deleted."))

    def action_issue(self):
        for gate_pass in self.filtered(lambda g: g.state == 'draft'):
            if not gate_pass.picking_ids:
                raise UserError(self.env._(
                    "Gate pass %s has no transfers. Link it from a receipt or delivery first.",
                    gate_pass.name))
            gate_pass.write({'state': 'issued', 'date_issued': fields.Datetime.now()})

    def action_reset_to_draft(self):
        for gate_pass in self.filtered(lambda g: g.state == 'issued'):
            gate_pass.state = 'draft'

    def _update_done_state(self):
        """Called after transfers are validated: done once every linked transfer is finished."""
        for gate_pass in self.filtered(lambda g: g.state == 'issued'):
            if gate_pass.picking_ids and all(
                p.state in ('done', 'cancel') for p in gate_pass.picking_ids
            ):
                gate_pass.state = 'done'