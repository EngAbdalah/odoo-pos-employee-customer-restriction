from odoo import api, models, _
from odoo.exceptions import AccessError


class PosOrder(models.Model):
    _inherit = "pos.order"

    @api.model
    def _extract_employee_id(self, value):
        """Normalize a many2one value coming from POS JSON payloads."""
        if isinstance(value, int):
            return value
        if isinstance(value, (list, tuple)) and value:
            return value[0] if isinstance(value[0], int) else False
        if isinstance(value, dict):
            return value.get("id")
        return False

    @api.model
    def _process_order(self, order, existing_order):
        session = self.env["pos.session"].browse(order.get("session_id")).exists()
        if session and session.config_id.enable_employee_customer_restriction:
            partner_id = order.get("partner_id")
            if isinstance(partner_id, (list, tuple)):
                partner_id = partner_id[0] if partner_id else False
            elif isinstance(partner_id, dict):
                partner_id = partner_id.get("id")

            if partner_id:
                employee_id = self._extract_employee_id(order.get("employee_id"))
                employee = self.env["hr.employee"].browse(employee_id).exists()
                if not employee:
                    raise AccessError(_("Cannot validate the POS customer: cashier information is missing."))
                partner = self.env["res.partner"].browse(partner_id).exists()
                if not partner:
                    raise AccessError(_("The selected POS customer no longer exists."))
                partner._check_pos_customer_assignment(employee, session.config_id)

        return super()._process_order(order, existing_order)
