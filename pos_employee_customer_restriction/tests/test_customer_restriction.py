from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosEmployeeCustomerRestriction(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.employee_a = cls.env["hr.employee"].create({
            "name": "POS Restriction Employee A",
            "company_id": cls.company.id,
        })
        cls.employee_b = cls.env["hr.employee"].create({
            "name": "POS Restriction Employee B",
            "company_id": cls.company.id,
        })
        cls.customer_a = cls.env["res.partner"].create({
            "name": "POS Restriction Customer A",
            "pos_assigned_employee_id": cls.employee_a.id,
        })
        cls.customer_b = cls.env["res.partner"].create({
            "name": "POS Restriction Customer B",
            "pos_assigned_employee_id": cls.employee_b.id,
        })
        cls.customer_shared = cls.env["res.partner"].create({
            "name": "POS Restriction Shared Customer",
        })

    def test_customer_assignment_field_is_available(self):
        self.assertEqual(self.customer_a.pos_assigned_employee_id, self.employee_a)
        self.assertFalse(self.customer_shared.pos_assigned_employee_id)

    def test_shared_customer_domain(self):
        config = self.env["pos.config"].new({
            "name": "POS Restriction Test",
            "company_id": self.company.id,
            "allow_unassigned_customers": True,
        })
        domain = self.env["res.partner"]._get_pos_employee_customer_domain(
            config, self.employee_a
        )
        visible = self.env["res.partner"].search(domain)
        self.assertIn(self.customer_a, visible)
        self.assertIn(self.customer_shared, visible)
        self.assertNotIn(self.customer_b, visible)

    def test_unassigned_customer_can_be_disabled(self):
        config = self.env["pos.config"].new({
            "name": "POS Restriction Test",
            "company_id": self.company.id,
            "allow_unassigned_customers": False,
        })
        domain = self.env["res.partner"]._get_pos_employee_customer_domain(
            config, self.employee_a
        )
        visible = self.env["res.partner"].search(domain)
        self.assertIn(self.customer_a, visible)
        self.assertNotIn(self.customer_shared, visible)
        self.assertNotIn(self.customer_b, visible)

    def test_manager_visibility_setting_defaults_to_enabled(self):
        config = self.env["pos.config"].new({
            "name": "POS Restriction Test",
            "company_id": self.company.id,
        })
        self.assertTrue(config.employee_customer_manager_see_all)
        self.assertTrue(config.allow_unassigned_customers)
        self.assertFalse(config.enable_employee_customer_restriction)
