# Stock Inventory Report (Odoo 20)

A wizard-based stock report with warehouse and product-category filters,
available as PDF and Excel.

## Install
1. Copy `stock_inventory_report` into an addons path.
2. Ensure Python package `XlsxWriter` is installed in the Odoo environment:
   `uv pip install XlsxWriter`
3. Restart Odoo and update the Apps list.
4. Install **Stock Inventory Report**.
5. Open Inventory and choose **Stock Inventory Report**.

## Quantity definitions
- On Hand: sum of `stock.quant.quantity` in internal locations under the warehouse.
- Reserved: sum of `stock.quant.reserved_quantity` in those locations.
- Available: On Hand minus Reserved.

The report includes products with a non-zero on-hand or reserved quantity.
It uses the product's inventory unit of measure. It does not include valuation.

## Important implementation notes
- The wizard is limited to the active company.
- Selecting no warehouse includes all warehouses of the active company.
- Selecting a category includes that category and its child categories.
- Stock is grouped by product and warehouse.
- The report deliberately does not add a grand total across different units of measure.
- Review access rights and multi-company rules before deploying to production.
