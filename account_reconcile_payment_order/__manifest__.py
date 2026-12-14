{
    'name': 'Account Reconcile Payment Order',
    'summary': 'Reconcile bank statement lines with whole payment orders',
    'author': 'Oriol Piera',
    'website': 'https://github.com/oriolpiera/afa_modules',
    'category': 'Accounting',
    'version': '19.0.1.0.0',
    'license': 'AGPL-3',
    'development_status': 'Beta',
    'depends': [
        'account_payment_order',
        'account_reconcile_oca',
    ],
    'data': [
        'views/account_bank_statement_line_views.xml',
    ],
    'installable': True,
    'application': False,
}
