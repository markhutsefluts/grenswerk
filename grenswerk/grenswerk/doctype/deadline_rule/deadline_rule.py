# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

import frappe
from frappe import _
from frappe.model.document import Document


class DeadlineRule(Document):
	def validate(self):
		if self.length < 1:
			frappe.throw(_("Length must be at least 1."))
		if (self.max_gap or 0) < 0:
			frappe.throw(_("Maximum Interruption cannot be negative."))

	def on_update(self):
		frappe.msgprint(
			_("Existing placements keep their dates until they are saved again."),
			indicator="blue",
			alert=True,
		)
