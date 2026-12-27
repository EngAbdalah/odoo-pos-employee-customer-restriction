{
    "name": "POS Employee Customer Restriction",
    "version": "20.0.1.0.0",
    "category": "Sales/Point of Sale",
    "summary": "Limit POS customer visibility by the logged-in HR employee",
    "description": """
Restrict customer selection in the Point of Sale according to the logged-in
HR employee. Customers without an assigned employee can optionally remain
available to every cashier. Includes POS configuration options and backend
validation when POS orders are processed.

This module requires POS - HR (pos_hr), so cashiers use Odoo's native employee
login and switching mechanism.
    """,
    "author": "Abdallah Ahmed",
    "website": "https://wa.me/201153110580 ",
    "depends": ["point_of_sale", "pos_hr", "hr"],
    "data": [
        "views/pos_config_views.xml",
        "views/res_partner_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_employee_customer_restriction/static/src/app/partner_list.js",
        ],
        "images": [
            "images/banner.png",
        ],
    },
    "license": "LGPL-3",
    "installable": True,
    "application": False,
}
