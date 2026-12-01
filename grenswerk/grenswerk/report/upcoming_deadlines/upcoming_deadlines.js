// Copyright (c) 2026, Grenswerk contributors
// License: GNU General Public License v3. See LICENSE

frappe.query_reports["Upcoming Deadlines"] = {
	filters: [
		{
			fieldname: "days",
			label: __("Days Ahead"),
			fieldtype: "Int",
			default: 90,
		},
	],
};
