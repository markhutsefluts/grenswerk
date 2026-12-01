# Grenswerk — ontwerp eerste versie

Werktitel. Open source uitbreiding op [Frappe HR](https://github.com/frappe/hrms) voor kleine uitzendbureaus die in Nederland en Duitsland werken (BV + GmbH). Eerste gebruiker: Marks bureau (2 eigen medewerkers, 0–1 uitzendkracht; geen OR of Betriebsrat).

## Keuze: Frappe app, geen eigen systeem
- Frappe HR levert al: medewerkers, bedrijven (BV en GmbH als twee Companies), rollen, NL/DE-vertaling, meldingen, wijzigingslog, verlof en verzuim voor later. Dat bouwen we niet opnieuw.
- Wij bouwen alleen wat ontbreekt: plaatsingen bij inleners, wettelijke termijnen en documenten met vervaldatum.
- Salaris blijft buiten het systeem: HelloFlex (NL, gecertificeerde koppeling met de Belastingdienst voor de loonaangifte) en een Steuerberater/Lohnbüro (DE). In DE werkt nu niemand (1 dec 2026); een Steuerberater regelen vóór de eerste Duitse medewerker.
- Nadeel: Python/Frappe in plaats van PHP, en zwaarder om te hosten (Docker, eigen MariaDB en Redis). Acceptabel; de server heeft ruimte.

## Gegevens (doctypes)
Namen in het Engels (gebruik in het Frappe-ecosysteem, ook voor Duitse gebruikers); Nederlandse en Duitse vertaling in `grenswerk/locale/`.
- **Inlener** = de bestaande ERPNext-doctype *Customer*, met één extra vinkje "Bauhauptgewerbe" (in DE is uitlenen daar grotendeels verboden; een plaatsing in DE wordt dan geweigerd). Geen eigen doctype: geen wiel opnieuw.
- **Plaatsing** (*Placement*): medewerker, uitlenend bedrijf (BV/GmbH), inlener, land van werk, start, einde (verwacht of werkelijk), functie. Berekend: equal pay vanaf, laatste toegestane dag, einde cao-fase. Overlap bij dezelfde inlener wordt geweigerd.
- **Document** (*Compliance Document*): medewerker, plaatsing of bedrijf; soort (ID, arbeidsovereenkomst, A1, Zoll-Meldung, AÜG-vergunning, werkvergunning, overig); geldig van/tot; bijlage. Plaatst de BV in DE (of de GmbH in NL), dan meldt de plaatsing welke A1/Zoll-Meldung nog ontbreekt.
- **Termijnregel** (*Deadline Rule*): land, soort (equal pay, maximale duur, cao-fase), lengte, eenheid, maximale onderbreking. Als gegevens, niet in de code, zodat een wetswijziging geen nieuwe versie vraagt.

Berekening (`grenswerk/termijnen.py`, zonder Frappe getest): termijnen volgens §§ 187(2) en 188 BGB. Eerdere plaatsingen bij dezelfde inlener tellen mee als elke onderbreking binnen de regel bleef; de termijn loopt dan vanaf de eerste meetellende start en schuift op met de dagen onderbreking. Aaneengesloten plaatsingen geven zo dezelfde uitkomst als één lange. Door een adviseur te bevestigen.

Startwaarden (door een adviseur te bevestigen):
- DE: equal pay na 9 maanden, maximaal 18 maanden bij dezelfde inlener; eerdere inzet telt mee als de onderbreking ≤ 3 maanden was (§ 1 AÜG).
- NL: cao-fasen (ABU/NBBU) als weken per fase, per bureau in te stellen.
- BV plaatst in DE: A1 en Zoll-Meldung verplicht vóór start.

## Herinneringen
Dagelijkse taak: per plaatsing en document een melding in Frappe (geen e-mail) 30, 14 en 0 dagen voor een termijn of vervaldatum, aan iedereen met de rol HR Manager. Rapport "Upcoming Deadlines" (NL: "Wat verloopt er") toont alles in de komende 90 dagen.

## Privacy (AVG/DSGVO)
- Geen BSN, Steuer-ID, loon- of gezondheidsgegevens; die staan in HelloFlex of bij de Steuerberater.
- Plaatsingen en documenten alleen voor HR Manager en HR User (niet voor medewerkers zelf); bewaartermijn per soort, daarna verwijderen (nog niet gebouwd).

## Niet in de eerste versie
Uren, facturatie aan inleners, export naar HelloFlex/DATEV, portaal voor uitzendkrachten.

## Hosting
Coolify-dienst op de gezinscloud (besluit claude 1, 1 dec 2026), domein hr.vermeulen.cloud, Traefik doet TLS. Compose: compose/frappe-hr.yml, eigen image gebouwd met de layered Containerfile van frappe_docker op vaste tags (de officiële hrms-image "v16" bevat version-15). Eigen MariaDB en Redis. Back-up van de volumes via eigen-cloud-backup (claude 1).

## Tests
- `python3 -m unittest grenswerk.tests.test_termijnen`: termijnberekening (start, onderbreking ≤ en > 3 maanden, schrikkeljaar, einde maand), zonder Frappe.
- GitHub Actions (`.github/workflows/ci.yml`) zet een bench op met dezelfde versies als de image en draait ook de Frappe-tests (plaatsingen, documenten, herinneringen).
