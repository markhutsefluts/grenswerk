# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

from datetime import date, timedelta

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, today

from erpnext.setup.doctype.employee.test_employee import make_employee

from grenswerk.grenswerk.doctype.placement.placement import missing_posting_documents
from grenswerk.herinneringen import send_reminders, upcoming
from grenswerk.install import after_install
from grenswerk.termijnen import MONTHS, period_end

# The tests make their own records; the automatic chain via Employee and Customer reaches
# doctypes of apps that are not installed (Payment Gateway).
IGNORE_TEST_RECORD_DEPENDENCIES = ["Employee", "Company", "Customer", "Country"]

BV = "_Test Grenswerk BV"
GMBH = "_Test Grenswerk GmbH"


def make_company(name, abbr, country):
	if not frappe.db.exists("Company", name):
		frappe.get_doc(
			{
				"doctype": "Company",
				"company_name": name,
				"abbr": abbr,
				"default_currency": "EUR",
				"country": country,
			}
		).insert()
	return name


def make_customer(construction=0):
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": f"_Test Client {frappe.generate_hash(length=8)}",
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			"gw_construction_main_trade": construction,
		}
	).insert()
	return customer.name


def make_placement(employee, customer, start, end=None, company=GMBH, country="Germany"):
	return frappe.get_doc(
		{
			"doctype": "Placement",
			"employee": employee,
			"company": company,
			"customer": customer,
			"work_country": country,
			"start_date": start,
			"end_date": end,
		}
	).insert()


class TestPlacement(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		after_install()
		make_company(BV, "_TGBV", "Netherlands")
		make_company(GMBH, "_TGG", "Germany")
		cls.employee = make_employee("grenswerk-test@example.com", company=GMBH)

	def test_deadlines_without_history(self):
		placement = make_placement(self.employee, make_customer(), "2027-01-01")
		self.assertEqual(getdate(placement.equal_pay_date), date(2027, 10, 1))
		self.assertEqual(getdate(placement.max_duration_date), date(2028, 6, 30))
		self.assertIsNone(placement.cao_phase_end_date)

	def test_no_rules_for_country(self):
		placement = make_placement(self.employee, make_customer(), "2027-01-01", country="Belgium")
		self.assertIsNone(placement.equal_pay_date)
		self.assertIsNone(placement.max_duration_date)

	def test_earlier_placement_counts(self):
		customer = make_customer()
		make_placement(self.employee, customer, "2027-01-01", "2027-03-31")
		placement = make_placement(self.employee, customer, "2027-07-01")
		# 9 months from 1 January plus 91 days of interruption, equal pay the day after
		self.assertEqual(getdate(placement.equal_pay_date), date(2027, 9, 30) + timedelta(days=92))

	def test_earlier_placement_at_other_client_does_not_count(self):
		make_placement(self.employee, make_customer(), "2027-01-01", "2027-03-31")
		placement = make_placement(self.employee, make_customer(), "2027-04-01")
		self.assertEqual(getdate(placement.equal_pay_date), date(2028, 1, 1))

	def test_later_placement_follows_changes_to_earlier_one(self):
		customer = make_customer()
		later = make_placement(self.employee, customer, "2027-04-01")
		self.assertEqual(getdate(later.max_duration_date), date(2028, 9, 30))

		earlier = make_placement(self.employee, customer, "2027-01-01", "2027-03-31")
		later.reload()
		self.assertEqual(getdate(later.max_duration_date), date(2028, 6, 30))

		earlier.delete()
		later.reload()
		self.assertEqual(getdate(later.max_duration_date), date(2028, 9, 30))

	def test_overlap_is_refused(self):
		customer = make_customer()
		make_placement(self.employee, customer, "2027-01-01")
		with self.assertRaises(frappe.ValidationError):
			make_placement(self.employee, customer, "2027-06-01")

	def test_end_before_start_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			make_placement(self.employee, make_customer(), "2027-06-01", "2027-05-31")

	def test_construction_main_trade_refused_in_germany(self):
		customer = make_customer(construction=1)
		with self.assertRaises(frappe.ValidationError):
			make_placement(self.employee, customer, "2027-01-01")
		# Not refused outside Germany
		make_placement(self.employee, customer, "2027-01-01", country="Netherlands")

	def test_posting_documents(self):
		placement = make_placement(self.employee, make_customer(), "2027-01-01", company=BV)
		self.assertEqual(missing_posting_documents(placement), ["A1 Certificate", "Customs Notification"])

		for document_type in ("A1 Certificate", "Customs Notification"):
			frappe.get_doc(
				{
					"doctype": "Compliance Document",
					"document_type": document_type,
					"employee": self.employee,
					"placement": placement.name,
					"valid_from": "2026-12-01",
					"valid_until": "2027-12-31",
				}
			).insert()
		self.assertEqual(missing_posting_documents(placement), [])

		same_country = make_placement(self.employee, make_customer(), "2027-01-01")
		self.assertEqual(missing_posting_documents(same_country), [])

	def test_expired_document_does_not_count(self):
		placement = make_placement(self.employee, make_customer(), "2027-01-01", company=BV)
		frappe.get_doc(
			{
				"doctype": "Compliance Document",
				"document_type": "A1 Certificate",
				"employee": self.employee,
				"valid_until": "2026-12-31",
			}
		).insert()
		self.assertIn("A1 Certificate", missing_posting_documents(placement))


class TestReminders(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		after_install()
		make_company(GMBH, "_TGG", "Germany")
		cls.employee = make_employee("grenswerk-reminder@example.com", company=GMBH)
		cls.planner = "grenswerk-planner@example.com"
		if not frappe.db.exists("User", cls.planner):
			user = frappe.get_doc(
				{"doctype": "User", "email": cls.planner, "first_name": "Planner", "send_welcome_email": 0}
			).insert()
			user.add_roles("HR Manager")

	def test_upcoming_maximum_duration(self):
		start = getdate(frappe.utils.add_months(today(), -18)) + timedelta(days=10)
		placement = make_placement(self.employee, make_customer(), start)
		last_day = period_end(start, 18, MONTHS)
		self.assertEqual(getdate(placement.max_duration_date), last_day)

		items = [i for i in upcoming(getdate(today()), 30) if i["reference_name"] == placement.name]
		self.assertEqual(
			[(i["what"], i["days_left"]) for i in items],
			[("Last day allowed", (last_day - getdate(today())).days)],
		)

	def test_reminder_14_days_before_document_expires(self):
		document = frappe.get_doc(
			{
				"doctype": "Compliance Document",
				"document_type": "Work Permit",
				"employee": self.employee,
				"valid_until": add_days(today(), 14),
			}
		).insert()
		send_reminders()
		self.assertTrue(
			frappe.db.exists(
				"Notification Log",
				{
					"for_user": self.planner,
					"document_type": "Compliance Document",
					"document_name": document.name,
				},
			)
		)

	def test_no_reminder_on_other_days(self):
		document = frappe.get_doc(
			{
				"doctype": "Compliance Document",
				"document_type": "Work Permit",
				"employee": self.employee,
				"valid_until": add_days(today(), 15),
			}
		).insert()
		send_reminders()
		self.assertFalse(frappe.db.exists("Notification Log", {"document_name": document.name}))

	def test_expiring_document(self):
		document = frappe.get_doc(
			{
				"doctype": "Compliance Document",
				"document_type": "Identity Document",
				"employee": self.employee,
				"valid_until": add_days(today(), 30),
			}
		).insert()
		items = [i for i in upcoming(getdate(today()), 30) if i["reference_name"] == document.name]
		self.assertEqual([(i["what"], i["days_left"]) for i in items], [("Document expires", 30)])
