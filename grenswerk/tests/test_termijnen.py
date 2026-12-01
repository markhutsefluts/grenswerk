# Copyright (c) 2026, Grenswerk contributors
# License: GNU General Public License v3. See LICENSE

import unittest
from datetime import date, timedelta

from grenswerk.termijnen import MONTHS, WEEKS, Period, counted_periods, deadline, period_end, reminder_due


class TestPeriodEnd(unittest.TestCase):
	def test_months_from_first_of_month(self):
		self.assertEqual(period_end(date(2027, 1, 1), 9, MONTHS), date(2027, 9, 30))
		self.assertEqual(period_end(date(2027, 1, 1), 18, MONTHS), date(2028, 6, 30))

	def test_months_mid_month(self):
		self.assertEqual(period_end(date(2027, 1, 15), 18, MONTHS), date(2028, 7, 14))

	def test_month_end_without_matching_day(self):
		self.assertEqual(period_end(date(2027, 1, 31), 1, MONTHS), date(2027, 2, 28))
		self.assertEqual(period_end(date(2027, 1, 30), 1, MONTHS), date(2027, 2, 28))
		self.assertEqual(period_end(date(2027, 3, 31), 6, MONTHS), date(2027, 9, 30))

	def test_leap_year(self):
		self.assertEqual(period_end(date(2028, 1, 31), 1, MONTHS), date(2028, 2, 29))
		self.assertEqual(period_end(date(2028, 2, 29), 12, MONTHS), date(2029, 2, 28))
		self.assertEqual(period_end(date(2027, 3, 1), 12, MONTHS), date(2028, 2, 29))

	def test_year_boundary(self):
		self.assertEqual(period_end(date(2027, 11, 10), 3, MONTHS), date(2028, 2, 9))

	def test_weeks(self):
		self.assertEqual(period_end(date(2027, 1, 4), 1, WEEKS), date(2027, 1, 10))
		self.assertEqual(period_end(date(2027, 1, 4), 78, WEEKS), date(2028, 7, 2))

	def test_invalid(self):
		with self.assertRaises(ValueError):
			period_end(date(2027, 1, 1), 0, MONTHS)
		with self.assertRaises(ValueError):
			period_end(date(2027, 1, 1), 1, "Days")


class TestDeadline(unittest.TestCase):
	earlier = Period(date(2027, 1, 1), date(2027, 3, 31))  # 90 days

	def test_without_history(self):
		self.assertEqual(deadline(date(2027, 1, 1), 9, MONTHS), date(2027, 9, 30))

	def test_gap_of_exactly_three_months_counts(self):
		start = date(2027, 7, 1)  # interruption 1 April to 30 June
		self.assertEqual(counted_periods(start, [self.earlier], 3, MONTHS), [self.earlier])
		# 9 months from 1 January, plus 91 days of interruption
		self.assertEqual(
			deadline(start, 9, MONTHS, [self.earlier], 3, MONTHS), date(2027, 9, 30) + timedelta(days=91)
		)

	def test_gap_longer_than_three_months_does_not_count(self):
		start = date(2027, 7, 2)
		self.assertEqual(counted_periods(start, [self.earlier], 3, MONTHS), [])
		self.assertEqual(deadline(start, 9, MONTHS, [self.earlier], 3, MONTHS), date(2028, 4, 1))

	def test_directly_following_period_counts(self):
		start = date(2027, 4, 1)
		self.assertEqual(deadline(start, 18, MONTHS, [self.earlier], 3, MONTHS), date(2028, 6, 30))

	def test_chain_stops_at_first_long_gap(self):
		old = Period(date(2026, 1, 1), date(2026, 6, 30))  # 6 months before self.earlier
		middle = self.earlier
		start = date(2027, 5, 1)
		self.assertEqual(counted_periods(start, [old, middle], 3, MONTHS), [middle])

	def test_chain_of_two(self):
		first = Period(date(2027, 1, 1), date(2027, 1, 31))  # 31 days
		second = Period(date(2027, 3, 1), date(2027, 3, 31))  # 31 days
		start = date(2027, 5, 1)
		self.assertEqual(counted_periods(start, [second, first], 3, MONTHS), [second, first])
		# 9 months from 1 January, plus February (28 days) and April (30 days)
		self.assertEqual(
			deadline(start, 9, MONTHS, [first, second], 3, MONTHS), date(2027, 9, 30) + timedelta(days=58)
		)

	def test_ongoing_and_overlapping_periods_are_ignored(self):
		start = date(2027, 5, 1)
		periods = [Period(date(2027, 4, 1)), Period(date(2027, 4, 1), date(2027, 5, 15))]
		self.assertEqual(counted_periods(start, periods, 3, MONTHS), [])

	def test_no_gap_allowed(self):
		start = date(2027, 4, 2)
		self.assertEqual(counted_periods(start, [self.earlier], 0, MONTHS), [])
		self.assertEqual(counted_periods(date(2027, 4, 1), [self.earlier], 0, MONTHS), [self.earlier])


class TestReminder(unittest.TestCase):
	def test_days(self):
		target = date(2027, 6, 30)
		self.assertTrue(reminder_due(date(2027, 5, 31), target))
		self.assertTrue(reminder_due(date(2027, 6, 16), target))
		self.assertTrue(reminder_due(target, target))
		self.assertFalse(reminder_due(date(2027, 6, 15), target))
		self.assertFalse(reminder_due(date(2027, 7, 1), target))


if __name__ == "__main__":
	unittest.main()
