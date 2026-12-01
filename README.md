# Grenswerk

Extension for [Frappe HR](https://github.com/frappe/hrms) for small staffing agencies working in the Netherlands and Germany: placements with clients, statutory deadlines (equal pay, maximum assignment length) and documents that expire.

Status: first version, not yet used with real data. Design: [ONTWERP.md](ONTWERP.md) (Dutch).

Not affiliated with GrensWerk, the cross-border job placement service in Gronau.

## What it adds

- **Placement**: an employee at a client (an ERPNext Customer), with the lending company and the country of work. Equal pay date, last allowed day and end of the CAO phase are calculated from the Deadline Rules of that country, counting earlier placements at the same client when the interruption was short enough.
- **Deadline Rule**: the legal periods as data. Installs two starting rules for Germany (§ 8(4) and § 1(1b) AÜG: equal pay after 9 months, at most 18 months, interruptions up to 3 months count). Have them checked by an adviser.
- **Compliance Document**: ID, contract, A1 certificate, customs notification, AÜG permit, work permit, with expiry date. A placement abroad lists the posting documents still missing.
- Placements in Germany at a client marked *Bauhauptgewerbe* are refused (§ 1b AÜG).
- A daily in-app reminder to HR Managers 30, 14 and 0 days before each date, and the report **Upcoming Deadlines**.
- Dutch and German translations.

## Install

```
bench get-app https://github.com/markhutsefluts/grenswerk
bench --site <site> install-app grenswerk
```

Requires Frappe HR 16. Tests: `python3 -m unittest grenswerk.tests.test_termijnen` (no Frappe needed) and `bench --site <site> run-tests --app grenswerk`.

## Image

`.github/workflows/image.yml` builds a Frappe HR image from pinned versions (`docker/apps.json`) and publishes it as `ghcr.io/markhutsefluts/grenswerk-frappe-hr`. `compose/frappe-hr.yml` runs it.

## License

GPL-3.0, like Frappe HR.
