import base64
import io

from PIL import Image

from odoo import fields, models, _
from odoo.exceptions import UserError
from odoo.tools.binary import BinaryBytes
from odoo.tools.float_utils import float_is_zero, float_round


class StockInventoryReportWizard(models.TransientModel):
    _name = "stock.inventory.report.wizard"
    _description = "Stock Inventory Report Wizard"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        readonly=True,
    )
    warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Warehouse",
        domain="[('company_id', '=', company_id)]",
    )
    category_id = fields.Many2one(
        "product.category",
        string="Product Category",
    )
    
    def _get_report_data(self):
        self.ensure_one()

        warehouses = self.warehouse_id or self.env[
            "stock.warehouse"
        ].search([
            ("company_id", "=", self.company_id.id)
        ], order="name, id")

        if not warehouses:
            raise UserError(_("No warehouses found."))

        lines = []

        for warehouse in warehouses:

            domain = [
                (
                    "location_id",
                    "child_of",
                    warehouse.view_location_id.id
                ),
                ("location_id.usage", "=", "internal"),
            ]

            if self.category_id:
                domain.append((
                    "product_id.product_tmpl_id.categ_id",
                    "child_of",
                    self.category_id.id
                ))

            quants = self.env["stock.quant"].search(domain)

            # Aggregate quantities by product.
            product_totals = {}

            for quant in quants:
                product = quant.product_id

                if product.id not in product_totals:
                    product_totals[product.id] = {
                        "product": product,
                        "on_hand": 0.0,
                        "reserved": 0.0,
                    }

                product_totals[product.id]["on_hand"] += quant.quantity
                product_totals[product.id]["reserved"] += (
                    quant.reserved_quantity
                )

            for values in product_totals.values():

                product = values["product"]

                on_hand = values["on_hand"]
                reserved = values["reserved"]
                available = on_hand - reserved

                # Ignore products with no stock.
                if not on_hand and not reserved:
                    continue

                lines.append({
                    "product": product.display_name,
                    "default_code": product.default_code or "",
                    "category": product.categ_id.display_name,
                    "warehouse": warehouse.display_name,
                    "on_hand": on_hand,
                    "reserved": reserved,
                    "available": available,
                    "uom": product.uom_id.name,
                    "warehouse_id": warehouse.id,
                    "uom_id": product.uom_id.id,
                })

        lines.sort(key=lambda line: (
            line["warehouse"],
            line["category"],
            line["product"],
        ))

        return {
            "company": self.company_id,
            "warehouse_label": (
                self.warehouse_id.display_name
                if self.warehouse_id
                else _("All Warehouses")
            ),
            "category_label": (
                self.category_id.display_name
                if self.category_id
                else _("All Categories")
            ),
            "date": fields.Date.context_today(self),
            "lines": lines,
        }


    def action_print_pdf(self):
        self.ensure_one()
        return self.env.ref(
            "stock_inventory_report.action_stock_inventory_report_pdf"
        ).report_action(self)

    def action_export_xlsx(self):
        self.ensure_one()
        try:
            import xlsxwriter
        except ImportError as exc:
            raise UserError(_(
                "The Python package XlsxWriter is required. Install it in your Odoo "
                "environment with: uv pip install XlsxWriter"
            )) from exc

        data = self._get_report_data()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True})
        sheet = workbook.add_worksheet("Stock Inventory")

        title_fmt = workbook.add_format({
            "bold": True, "font_size": 16, "valign": "vcenter"
        })
        meta_fmt = workbook.add_format({"font_size": 10})
        header_fmt = workbook.add_format({
            "bold": True, "bg_color": "#E8E8E8", "border": 1,
            "text_wrap": True, "valign": "vcenter",
        })
        text_fmt = workbook.add_format({"border": 1, "valign": "vcenter"})
        qty_fmt = workbook.add_format({
            "border": 1, "num_format": "0.00###", "align": "right",
        })

        sheet.set_column("A:A", 32)
        sheet.set_column("B:B", 18)
        sheet.set_column("C:C", 22)
        sheet.set_column("D:D", 24)
        sheet.set_column("E:G", 16)
        sheet.set_column("H:H", 14)
        sheet.set_row(0, 28)

        # Insert the active company's configured logo when one is available.
        if data["company"].logo:
            try:
                image = Image.open(io.BytesIO(data["company"].logo.content))
                image.thumbnail((200, 55))
                logo_stream = io.BytesIO()
                image.convert("RGBA").save(logo_stream, format="PNG")

                sheet.insert_image("A1", "company_logo.png", {
                    "image_data": logo_stream,
                    "object_position": 1,
                })
            except (OSError, ValueError):
                # Skip logos Pillow can't read, such as SVG.
                pass

        sheet.merge_range("C1:H1", data["company"].name, title_fmt)
        sheet.merge_range("C2:H2", "Stock Inventory Report", title_fmt)
        sheet.merge_range("A4:H4", f"Warehouse: {data['warehouse_label']}", meta_fmt)
        sheet.merge_range("A5:H5", f"Category: {data['category_label']}", meta_fmt)
        sheet.merge_range("A6:H6", f"Generated: {data['date']}", meta_fmt)

        headers = [
            "Product", "Internal Reference", "Category", "Warehouse",
            "On Hand", "Reserved", "Available", "Unit of Measure",
        ]
        header_row = 7
        for col, header in enumerate(headers):
            sheet.write(header_row, col, header, header_fmt)

        for row_index, line in enumerate(data["lines"], start=header_row + 1):
            sheet.write(row_index, 0, line["product"], text_fmt)
            sheet.write(row_index, 1, line["default_code"], text_fmt)
            sheet.write(row_index, 2, line["category"], text_fmt)
            sheet.write(row_index, 3, line["warehouse"], text_fmt)
            sheet.write_number(row_index, 4, line["on_hand"], qty_fmt)
            sheet.write_number(row_index, 5, line["reserved"], qty_fmt)
            sheet.write_number(row_index, 6, line["available"], qty_fmt)
            sheet.write(row_index, 7, line["uom"], text_fmt)

        last_row = max(header_row, header_row + len(data["lines"]))
        sheet.autofilter(header_row, 0, last_row, len(headers) - 1)
        sheet.freeze_panes(header_row + 1, 0)
        sheet.set_landscape()
        sheet.fit_to_pages(1, 0)
        sheet.set_margins(0.25, 0.25, 0.5, 0.5)

        workbook.close()
        output.seek(0)

        attachment = self.env["ir.attachment"].create({
            "name": f"Stock_Inventory_{fields.Date.context_today(self)}.xlsx",
            "raw": BinaryBytes(output.getvalue()),
            "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "res_model": self._name,
            "res_id": self.id,
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment.id}?download=true",
            "target": "self",
        }
