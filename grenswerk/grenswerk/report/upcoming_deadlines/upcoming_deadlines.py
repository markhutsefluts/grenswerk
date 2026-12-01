# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

from frappe import _
from frappe.utils import cint, getdate, today

from grenswerk.herinneringen import upcoming


def execute(filters=None):
	filters = filters or {}
	horizon = cint(filters.get("days")) or 90
	columns = [
		{"fieldname": "date", "label": _("Date"), "fieldtype": "Date", "width": 110},
		{"fieldname": "days_left", "label": _("Days Left"), "fieldtype": "Int", "width": 90},
		{"fieldname": "what", "label": _("What"), "fieldtype": "Data", "width": 160},
		{"fieldname": "employee_name", "label": _("Employee"), "fieldtype": "Data", "width": 180},
		{"fieldname": "detail", "label": _("Client or Document"), "fieldtype": "Data", "width": 200},
		{
			"fieldname": "reference_doctype",
			"label": _("Type"),
			"fieldtype": "Link",
			"options": "DocType",
			"hidden": 1,
		},
		{
			"fieldname": "reference_name",
			"label": _("Reference"),
			"fieldtype": "Dynamic Link",
			"options": "reference_doctype",
			"width": 150,
		},
	]
	rows = upcoming(getdate(today()), horizon)
	for row in rows:
		row["what"] = _(row["what"])
	return columns, rows
