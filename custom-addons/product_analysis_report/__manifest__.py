{
    'name': 'Burki Extras',
    'version': '20.0.1.0.0',
    'summary': 'Delivery priority kanban, tracking checks, product analysis report',
    'author': 'Burki Technologies',
    'license': 'LGPL-3',
    'category': 'Supply Chain/Inventory',
    'depends': [
        'sale_stock', 
        'purchase_stock'
    ],
    'data': [
        'security/ir.access.csv',
        'data/burki_extras_data.xml',
        'views/stock_picking_kanban_views.xml',
        'views/report_product_analysis_views.xml',
    ],
    'demo': ['demo/burki_extras_demo.xml'],
    'installable': True,
    'application': False,
}