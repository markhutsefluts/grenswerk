# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class ComplianceDocument(Document):
	def validate(self):
		if self.placement and not self.employee:
			self.employee = frappe.db.get_value("Placement", self.placement, "employee")
		if not (self.employee or self.placement or self.company):
			frappe.throw(_("Set an Employee, a Placement or a Company."))
		if self.placement and frappe.db.get_value("Placement", self.placement, "employee") != self.employee:
			frappe.throw(_("Placement {0} belongs to another employee.").format(frappe.bold(self.placement)))
		if self.valid_from and self.valid_until and getdate(self.valid_until) < getdate(self.valid_from):
			frappe.throw(_("Valid Until cannot be before Valid From."))
