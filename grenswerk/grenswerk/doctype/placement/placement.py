# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

from datetime import timedelta

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from grenswerk.termijnen import Period, deadline

GERMANY = "Germany"

# Deadline Rule type -> (Placement field, days after the last day of the period)
DEADLINE_FIELDS = {
	"Equal pay": ("equal_pay_date", 1),
	"Maximum duration": ("max_duration_date", 0),
	"CAO phase": ("cao_phase_end_date", 0),
}

# Documents a placement outside the country of the lending company needs before it starts
POSTING_DOCUMENTS = ["A1 Certificate"]
POSTING_DOCUMENTS_GERMANY = ["Customs Notification"]


class Placement(Document):
	def validate(self):
		self.validate_dates()
		self.validate_construction_ban()
		self.validate_overlap()
		self.set_deadlines()

	def on_update(self):
		self.warn_missing_documents()
		update_later_placements(self, deleted=False)

	def on_trash(self):
		update_later_placements(self, deleted=True)

	def validate_dates(self):
		if self.end_date and getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("End Date cannot be before Start Date."))

	def validate_construction_ban(self):
		if self.work_country != GERMANY:
			return
		if frappe.db.get_value("Customer", self.customer, "gw_construction_main_trade"):
			frappe.throw(
				_(
					"Client {0} is in the construction main trade (Bauhauptgewerbe). Temporary agency work there is largely banned in Germany (§ 1b AÜG)."
				).format(frappe.bold(self.customer))
			)

	def validate_overlap(self):
		start = getdate(self.start_date)
		for name, other in self.other_placements():
			if other.start <= self.period_end() and (other.end is None or other.end >= start):
				frappe.throw(
					_("This employee already has placement {0} at client {1} in this period.").format(
						frappe.bold(name), frappe.bold(self.customer)
					)
				)

	def period_end(self):
		return getdate(self.end_date) if self.end_date else getdate("9999-12-31")

	def other_placements(self, exclude=None):
		rows = frappe.get_all(
			"Placement",
			filters={
				"employee": self.employee,
				"customer": self.customer,
				"name": ("not in", [self.name or "", exclude or ""]),
			},
			fields=["name", "start_date", "end_date"],
		)
		return [(row.name, Period(getdate(row.start_date), as_date(row.end_date))) for row in rows]

	def calculate_deadlines(self, exclude=None):
		values = {fieldname: None for fieldname, _days in DEADLINE_FIELDS.values()}
		rules = frappe.get_all(
			"Deadline Rule",
			filters={"country": self.work_country, "enabled": 1},
			fields=["deadline_type", "length", "unit", "max_gap", "gap_unit"],
		)
		if not rules:
			return values
		start = getdate(self.start_date)
		previous = [period for _name, period in self.other_placements(exclude)]
		for rule in rules:
			fieldname, days_after = DEADLINE_FIELDS[rule.deadline_type]
			last_day = deadline(start, rule.length, rule.unit, previous, rule.max_gap or 0, rule.gap_unit)
			values[fieldname] = last_day + timedelta(days=days_after)
		return values

	def set_deadlines(self):
		self.update(self.calculate_deadlines())

	def warn_missing_documents(self):
		missing = [_(d) for d in missing_posting_documents(self)]
		if missing:
			frappe.msgprint(
				_("Documents needed before the start of this placement: {0}").format(", ".join(missing)),
				title=_("Missing documents"),
				indicator="orange",
			)


def missing_posting_documents(placement):
	company_country = frappe.db.get_value("Company", placement.company, "country")
	if not company_country or company_country == placement.work_country:
		return []
	needed = list(POSTING_DOCUMENTS)
	if placement.work_country == GERMANY:
		needed += POSTING_DOCUMENTS_GERMANY
	start = getdate(placement.start_date)
	missing = []
	for document_type in needed:
		documents = frappe.get_all(
			"Compliance Document",
			filters={"document_type": document_type, "employee": placement.employee},
			fields=["valid_from", "valid_until", "placement"],
		)
		# A document for another placement does not count; one without a placement does
		if not any(
			d.placement in (None, "", placement.name) and document_valid_on(d, start) for d in documents
		):
			missing.append(document_type)
	return missing


def document_valid_on(document, day):
	if document.valid_from and getdate(document.valid_from) > day:
		return False
	return not document.valid_until or getdate(document.valid_until) >= day


def as_date(value):
	"""getdate() returns today for an empty value; keep it empty."""
	return getdate(value) if value else None


def update_later_placements(changed, deleted):
	"""Earlier placements change the deadlines of later ones at the same client."""
	later = frappe.get_all(
		"Placement",
		filters={
			"employee": changed.employee,
			"customer": changed.customer,
			"start_date": (">", changed.start_date),
			"name": ("!=", changed.name),
		},
		pluck="name",
	)
	for name in later:
		placement = frappe.get_doc("Placement", name)
		values = placement.calculate_deadlines(exclude=changed.name if deleted else None)
		updates = {k: v for k, v in values.items() if as_date(placement.get(k)) != as_date(v)}
		if updates:
			placement.db_set(updates, update_modified=False)
