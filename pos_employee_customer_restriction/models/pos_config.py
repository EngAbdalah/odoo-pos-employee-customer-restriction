from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PosConfig(models.Model):
    _inherit = "pos.config"

    enable_employee_customer_restriction = fields.Boolean(
        string="Restrict Customers by Employee",
        default=False,
        help=(
            "When enabled, a POS cashier can select customers assigned to them. "
            "Customers without an assigned employee can optionally remain visible to all cashiers."
        ),
    )
    allow_unassigned_customers = fields.Boolean(
        string="Allow Unassigned Customers",
        default=True,
        help="When enabled, customers without a POS Assigned Employee are visible to every cashier.",
    )
    employee_customer_manager_see_all = fields.Boolean(
        string="Allow POS Managers to See All Customers",
        default=True,
        help="Employees configured with the POS Manager role can see all customers.",
    )

    @api.constrains("enable_employee_customer_restriction", "module_pos_hr")
    def _check_employee_customer_restriction_requires_pos_hr(self):
        for config in self:
            if config.enable_employee_customer_restriction and not config.module_pos_hr:
                raise ValidationError(_(
                    "Enable Employees (POS - HR) before enabling customer restrictions by employee."
                ))

    def _is_customer_restriction_manager(self, employee):
        self.ensure_one()
        if not self.employee_customer_manager_see_all or not employee:
            return False
        return bool(
            employee in self.manager_employee_ids
            or (
                employee.user_id
                and employee.user_id.has_group("point_of_sale.group_pos_manager")
            )
        )

    def _is_customer_restriction_employee_allowed(self, employee):
        self.ensure_one()
        if not employee or employee.company_id != self.company_id or not employee.active:
            return False
        allowed_employees = (
            self.cashier_employee_ids
            | self.manager_employee_ids
            | self.restrictive_employee_ids
            | self.supervised_employee_ids
        )
        return employee in allowed_employees or bool(
            employee.user_id and employee.user_id == self.current_user_id
        )
