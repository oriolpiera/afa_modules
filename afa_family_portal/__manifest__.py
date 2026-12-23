{
    'name': 'AFA Family Portal',
    'author': 'Oriol Piera',
    'version': '19.0.1.0.0',
    'summary': 'Family summary on the external portal home',
    'category': 'Website',
    'license': 'AGPL-3',
    'depends': [
        'portal',
        'afa_family',
        'afa_membership',
        'afa_service_subscription',
        'afa_acollida',
        'afa_extracurricular',
        'afa_sepa',
    ],
    'data': [
        'views/portal_templates.xml',
    ],
    'installable': True,
    'application': False,
}
