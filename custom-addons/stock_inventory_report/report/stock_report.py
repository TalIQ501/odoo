from odoo import api, models


class StockInventoryReport(models.AbstractModel):
    _name = "report.stock_inventory_report.stock_inventory_report_template"
    _description = "Stock Inventory PDF Report"

    @api.model
    def _get_report_values(self, docids, data=None):
        wizard = self.env["stock.inventory.report.wizard"].browse(docids).exists()
        wizard.ensure_one()
        report_data = wizard._get_report_data()
        return {
            "doc_ids": wizard.ids,
            "doc_model": wizard._name,
            "docs": wizard,
            **report_data,
        }
