{
    'name': 'Product Sale, Purchase and Stock Analysis',
    'version': '20.0.1.0.0',
    'author': 'Burki Technologies',
    'license': 'LGPL-3',
    'category': 'Supply Chain/Inventory',
    'depends': ['sale', 'purchase', 'stock'],
    'data': [
        'security/ir.access.csv',
        'views/report_product_analysis_views.xml',
    ],
    'demo': ['demo/product_analysis_demo.xml'],
    'installable': True,
}