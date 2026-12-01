# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

"""Deadline calculation for placements, without Frappe so it can be tested on its own.

Periods follow §§ 187(2) and 188 BGB: the start day counts, a period of months ends the day
before the day with the same number in the last month, or on the last day of that month when
there is no such day.

Earlier placements at the same client count when each interruption was no longer than the
rule's maximum gap (§ 1(1b) and § 8(4) AÜG: three months). The period then runs from the first
of those placements and is extended by the days of interruption. To be confirmed by an adviser
before relying on it.
"""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

MONTHS = "Months"
WEEKS = "Weeks"
REMINDER_DAYS = (30, 14, 0)


@dataclass(frozen=True)
class Period:
	start: date
	end: date | None = None

	@property
	def days(self) -> int:
		return (self.end - self.start).days + 1


def period_end(start: date, length: int, unit: str) -> date:
	"""Last day of a period of `length` months or weeks that starts on `start`."""
	if length < 1:
		raise ValueError("length must be at least 1")
	if unit == WEEKS:
		return start + timedelta(weeks=length) - timedelta(days=1)
	if unit != MONTHS:
		raise ValueError(f"unknown unit {unit!r}")
	month_index = start.month - 1 + length
	year = start.year + month_index // 12
	month = month_index % 12 + 1
	last_day = calendar.monthrange(year, month)[1]
	if start.day > last_day:
		return date(year, month, last_day)
	return date(year, month, start.day) - timedelta(days=1)


def counted_periods(start: date, previous: list[Period], max_gap: int, gap_unit: str) -> list[Period]:
	"""The earlier periods that count towards a period starting on `start`."""
	finished = sorted(
		(p for p in previous if p.end is not None and p.end < start), key=lambda p: p.start, reverse=True
	)
	chain = []
	anchor = start
	for period in finished:
		if period.end >= anchor:
			continue
		if max_gap < 1:
			gap_allowed = period.end + timedelta(days=1) == anchor
		else:
			gap_allowed = anchor - timedelta(days=1) <= period_end(
				period.end + timedelta(days=1), max_gap, gap_unit
			)
		if not gap_allowed:
			break
		chain.append(period)
		anchor = period.start
	return chain


def deadline(
	start: date,
	length: int,
	unit: str,
	previous: list[Period] | None = None,
	max_gap: int = 0,
	gap_unit: str = MONTHS,
) -> date:
	"""Last day of the period, counted from the first earlier period that counts.

	The interruptions do not count, so the end moves later by their length. Periods that follow
	each other directly give the same result as one long period.
	"""
	chain = counted_periods(start, previous or [], max_gap, gap_unit)
	if not chain:
		return period_end(start, length, unit)
	first = chain[-1].start
	interrupted = (start - first).days - sum(p.days for p in chain)
	return period_end(first, length, unit) + timedelta(days=interrupted)


def reminder_due(today: date, target: date, days: tuple[int, ...] = REMINDER_DAYS) -> bool:
	return (target - today).days in days
