{
    'name': 'AFA Family Import',
    'author': 'Oriol Piera',
    'version': '19.0.2.1.1',
    'summary': 'Initial CSV/Excel load of families, membership intent, people and IBANs',
    'category': 'Services',
    'license': 'AGPL-3',
    'depends': ['afa_family', 'afa_school_course', 'afa_sepa'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/family_import_views.xml',
    ],
    'installable': True,
    'application': False,
}
