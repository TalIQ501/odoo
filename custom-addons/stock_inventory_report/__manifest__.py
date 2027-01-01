{
    "name": "Stock Inventory Report",
    "version": "20.0.1.0.0",
    "category": "Inventory/Inventory",
    "summary": "Filtered stock inventory report in PDF and Excel",
    "depends": ["stock", "web"],
    "external_dependencies": {"python": ["xlsxwriter"]},
    'data': [
        'security/ir.access.csv',
        'wizard/stock_report_wizard_views.xml',
        'report/stock_report_templates.xml',
        "views/menu_views.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
