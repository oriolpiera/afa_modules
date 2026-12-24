{
    'name': 'AFA Apparel Shop',
    'author': 'Oriol Piera',
    'version': '19.0.1.5.0',
    'summary': (
        'School apparel shop with pickup, bank transfer, AFA SEPA direct debit and Stripe '
        'card payments'
    ),
    'category': 'Sales',
    'license': 'AGPL-3',
    'depends': [
        'afa_member_pricing',
        'afa_sepa',
        'payment_custom',
        'payment_stripe',
        'website_sale_stock',
    ],
    'data': [
        'data/ir_cron.xml',
        'data/mail_template_paid_order.xml',
        'data/payment_provider_data.xml',
        'views/delivery_carrier_views.xml',
        'views/res_config_settings_views.xml',
        'views/sale_order_views.xml',
        'views/templates.xml',
    ],
    'demo': ['demo/apparel_stock_demo.xml'],
    'assets': {
        'web.assets_frontend': [
            'afa_apparel_shop/static/src/interactions/checkout.js',
            'afa_apparel_shop/static/src/js/sepa_consent.js',
        ],
    },
    'installable': True,
    'application': False,
}
