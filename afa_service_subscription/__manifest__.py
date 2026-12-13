{
    'name': 'AFA Monthly Service Subscriptions',
    'author': 'Oriol Piera',
    'version': '19.0.4.2.2',
    'summary': 'Staff-managed student subscriptions and monthly family invoices',
    'category': 'Services',
    'license': 'AGPL-3',
    'depends': ['afa_membership', 'account_payment_mode'],
    'data': [
        'security/ir.model.access.csv',
        'views/service_views.xml',
        'views/account_move_views.xml',
        'wizard/billing_views.xml',
    ],
    'installable': True,
    'application': False,
}
