from odoo import api, fields, models, _
from odoo.exceptions import AccessError
from odoo.fields import Domain


class ResPartner(models.Model):
    _inherit = "res.partner"

    pos_assigned_employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="POS Assigned Employee",
        index=True,
        ondelete="set null",
        help=(
            "When set, this customer is available in POS only to the assigned employee "
            "(and POS managers when the configuration allows it). Leave empty to make "
            "the customer available to all cashiers if the POS option is enabled."
        ),
    )

    @api.model
    def _get_pos_employee_customer_domain(self, config, employee):
        """Return the additional domain for one cashier and one POS config."""
        config.ensure_one()
        if config.allow_unassigned_customers:
            return Domain.OR([
                [("pos_assigned_employee_id", "=", False)],
                [("pos_assigned_employee_id", "=", employee.id)],
            ])
        return Domain([("pos_assigned_employee_id", "=", employee.id)])

    @api.model
    def _get_pos_employee_restriction_domain(self, config):
        """Return the cashier restriction domain for the current POS RPC, if any."""
        if not config or not config.enable_employee_customer_restriction:
            return Domain.TRUE

        cashier_id = self.env.context.get("current_cashier_id")
        if not cashier_id:
            # Initial POS loading happens before the cashier logs in. The client
            # filters its already-loaded customer records after employee login.
            return Domain.TRUE

        try:
            cashier_id = int(cashier_id)
        except (TypeError, ValueError):
            return Domain([("id", "=", 0)])

        employee = self.env["hr.employee"].browse(cashier_id).exists()
        if (
            not employee
            or not config._is_customer_restriction_employee_allowed(employee)
        ):
            return Domain([("id", "=", 0)])

        if config._is_customer_restriction_manager(employee):
            return Domain.TRUE

        return self._get_pos_employee_customer_domain(config, employee)

    @api.model
    def _load_pos_data_fields(self, config):
        fields_to_load = super()._load_pos_data_fields(config)
        if "pos_assigned_employee_id" not in fields_to_load:
            fields_to_load.append("pos_assigned_employee_id")
        return fields_to_load

    @api.model
    def _load_pos_data_domain(self, data):
        domain = super()._load_pos_data_domain(data)
        config = data.get("pos.config")
        restriction_domain = self._get_pos_employee_restriction_domain(config)
        return Domain.AND([domain, restriction_domain])

    @api.model
    def _load_pos_metadata(self, data, search_params={}):
        """Apply employee filtering to lazy searches without breaking POS search.

        Odoo 20 intentionally replaces the startup limited-partner domain with a
        user-entered search domain for lazy customer lookup. We therefore add
        only the employee restriction to that explicit search domain, rather
        than re-applying the startup limited-partner domain.
        """
        result = self._load_pos_data_domain_and_dependencies(data)
        requested_domain = search_params.get("domain")
        if requested_domain:
            config = data.get("pos.config", {}).get("records")
            restriction_domain = self._get_pos_employee_restriction_domain(config)
            effective_domain = Domain.AND([requested_domain, restriction_domain])
        else:
            effective_domain = result["domain"]
        data[self._name] = {
            **result,
            "records": self.search(
                domain=effective_domain,
                limit=search_params.get("limit", False),
                offset=search_params.get("offset", 0),
            ),
        }
        return data

    def _check_pos_customer_assignment(self, employee, config):
        """Raise when an order cashier selects a customer assigned elsewhere."""
        self.ensure_one()
        if not config.enable_employee_customer_restriction:
            return True
        if not employee:
            raise AccessError(_("A POS employee is required to select this customer."))
        if not config._is_customer_restriction_employee_allowed(employee):
            raise AccessError(_("The cashier is not allowed to use this POS configuration."))
        if config._is_customer_restriction_manager(employee):
            return True
        if not self.pos_assigned_employee_id:
            if config.allow_unassigned_customers:
                return True
            raise AccessError(_("This POS configuration does not allow unassigned customers."))
        if self.pos_assigned_employee_id != employee:
            raise AccessError(_("This customer is assigned to another employee."))
        return True
