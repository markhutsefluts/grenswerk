# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
	"Customer": [
		{
			"fieldname": "gw_construction_main_trade",
			"label": "Construction main trade (Bauhauptgewerbe)",
			"fieldtype": "Check",
			"insert_after": "customer_group",
			"description": "Placements in Germany are refused: § 1b AÜG largely bans temporary agency work here.",
		}
	]
}

# Starting values, to be confirmed by an adviser. Only added when missing, so local changes stay.
DEFAULT_RULES = [
	{
		"country": "Germany",
		"deadline_type": "Equal pay",
		"length": 9,
		"unit": "Months",
		"max_gap": 3,
		"gap_unit": "Months",
		"legal_basis": "§ 8(4) AÜG: equal pay after 9 months at the same client; earlier placements count if the interruption was at most 3 months.",
	},
	{
		"country": "Germany",
		"deadline_type": "Maximum duration",
		"length": 18,
		"unit": "Months",
		"max_gap": 3,
		"gap_unit": "Months",
		"legal_basis": "§ 1(1b) AÜG: at most 18 months at the same client; earlier placements count if the interruption was at most 3 months.",
	},
]


def after_install():
	create_custom_fields(CUSTOM_FIELDS, update=True)
	for rule in DEFAULT_RULES:
		if not frappe.db.exists("Country", rule["country"]):
			continue
		if frappe.db.exists(
			"Deadline Rule", {"country": rule["country"], "deadline_type": rule["deadline_type"]}
		):
			continue
		frappe.get_doc({"doctype": "Deadline Rule", **rule}).insert(ignore_permissions=True)
