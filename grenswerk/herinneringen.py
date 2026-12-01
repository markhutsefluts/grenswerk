# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

"""Upcoming deadlines and expiring documents, and the daily reminders about them."""

from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import getdate, today

from grenswerk.termijnen import REMINDER_DAYS, reminder_due

RECIPIENT_ROLE = "HR Manager"

PLACEMENT_DEADLINES = {
	"equal_pay_date": "Equal pay from",
	"max_duration_date": "Last day allowed",
	"cao_phase_end_date": "CAO phase ends",
}


def upcoming(day: date, horizon: int) -> list[dict]:
	"""Everything due between `day` and `horizon` days later, soonest first."""
	until = day + timedelta(days=horizon)
	items = []

	placements = frappe.get_all(
		"Placement",
		or_filters=[["end_date", "is", "not set"], ["end_date", ">=", day]],
		fields=["name", "employee_name", "customer", "end_date", *PLACEMENT_DEADLINES],
	)
	for placement in placements:
		for fieldname, label in PLACEMENT_DEADLINES.items():
			due = placement.get(fieldname)
			if not due or not day <= getdate(due) <= until:
				continue
			if placement.end_date and getdate(placement.end_date) < getdate(due):
				# The placement ends before the deadline matters
				continue
			items.append(
				{
					"date": getdate(due),
					"what": label,
					"reference_doctype": "Placement",
					"reference_name": placement.name,
					"employee_name": placement.employee_name,
					"detail": placement.customer,
				}
			)

	documents = frappe.get_all(
		"Compliance Document",
		filters=[["valid_until", "between", [day, until]]],
		fields=["name", "document_type", "employee_name", "company", "valid_until"],
	)
	for document in documents:
		items.append(
			{
				"date": getdate(document.valid_until),
				"what": "Document expires",
				"reference_doctype": "Compliance Document",
				"reference_name": document.name,
				"employee_name": document.employee_name,
				"detail": document.document_type
				if not document.company
				else f"{document.document_type}, {document.company}",
			}
		)

	for item in items:
		item["days_left"] = (item["date"] - day).days
	return sorted(items, key=lambda i: (i["date"], i["reference_name"]))


def recipients() -> list[str]:
	users = frappe.get_all(
		"Has Role",
		filters={"role": RECIPIENT_ROLE, "parenttype": "User"},
		pluck="parent",
		distinct=True,
	)
	return (
		frappe.get_all("User", filters={"name": ("in", users), "enabled": 1}, pluck="name") if users else []
	)


def send_reminders():
	"""Daily: an in-app notification 30, 14 and 0 days before each item. No email."""
	day = getdate(today())
	users = recipients()
	if not users:
		return
	for item in upcoming(day, max(REMINDER_DAYS)):
		if not reminder_due(day, item["date"]):
			continue
		subject = _("{0} on {1}: {2} ({3})").format(
			_(item["what"]),
			frappe.format(item["date"], {"fieldtype": "Date"}),
			item["employee_name"] or item["reference_name"],
			item["detail"] or "",
		)
		for user in users:
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"type": "Alert",
					"subject": subject,
					"for_user": user,
					"document_type": item["reference_doctype"],
					"document_name": item["reference_name"],
				}
			).insert(ignore_permissions=True)
