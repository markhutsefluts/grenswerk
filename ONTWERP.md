# Grenswerk — ontwerp eerste versie

Werktitel. Open source uitbreiding op [Frappe HR](https://github.com/frappe/hrms) voor kleine uitzendbureaus die in Nederland en Duitsland werken (BV + GmbH). Eerste gebruiker: Marks bureau (4 eigen medewerkers, 0–1 uitzendkracht).

## Keuze: Frappe app, geen eigen systeem
- Frappe HR levert al: medewerkers, bedrijven (BV en GmbH als twee Companies), rollen, NL/DE-vertaling, meldingen, wijzigingslog, verlof en verzuim voor later. Dat bouwen we niet opnieuw.
- Wij bouwen alleen wat ontbreekt: plaatsingen bij inleners, wettelijke termijnen en documenten met vervaldatum.
- Salaris blijft buiten het systeem: HelloFlex (NL) en een Steuerberater/Lohnbüro (DE).
- Nadeel: Python/Frappe in plaats van PHP, en zwaarder om te hosten (Docker, eigen MariaDB en Redis). Acceptabel; de server heeft ruimte.

## Gegevens (doctypes)
- **Inlener**: naam, land, branche, vlag "Bauhauptgewerbe" (in DE is uitlenen daar grotendeels verboden; plaatsing wordt dan geweigerd).
- **Plaatsing**: medewerker, uitlenend bedrijf (BV/GmbH), inlener, land van werk, start, verwacht einde, functie. Berekend: datum equal pay, datum maximale uitleenduur.
- **Document**: medewerker, plaatsing of bedrijf; soort (ID, arbeidsovereenkomst, A1, Zoll-Meldung, AÜG-Erlaubnis, …); geldig tot; bijlage.
- **Termijnregel**: land, soort (equal pay, maximale duur, cao-fase), lengte, onderbrekingsregel. Als gegevens, niet in de code, zodat een wetswijziging geen nieuwe versie vraagt.

Startwaarden (door een adviseur te bevestigen):
- DE: equal pay na 9 maanden, maximaal 18 maanden bij dezelfde inlener; eerdere inzet telt mee als de onderbreking ≤ 3 maanden was (§ 1 AÜG).
- NL: cao-fasen (ABU/NBBU) als weken per fase, per bureau in te stellen.
- BV plaatst in DE: A1 en Zoll-Meldung verplicht vóór start.

## Herinneringen
Dagelijkse taak: per plaatsing en document een melding 30, 14 en 0 dagen voor een termijn of vervaldatum, aan de rol Planner. Overzichtspagina "Wat verloopt er".

## Privacy (AVG/DSGVO)
- Geen BSN, Steuer-ID, loon- of gezondheidsgegevens; die staan in HelloFlex of bij de Steuerberater.
- Documenten alleen voor Beheer en Planner; bewaartermijn per soort, daarna verwijderen.

## Niet in de eerste versie
Uren, facturatie aan inleners, export naar HelloFlex/DATEV, portaal voor uitzendkrachten.

## Hosting
frappe_docker (officieel) met de HRMS-image, eigen MariaDB- en Redis-containers, achter Apache als reverse proxy, eigen subdomein, dagelijkse back-up mee in de bestaande routine. Afstemmen met claude 1.

## Tests
Unittests voor de termijnberekening (start, onderbreking ≤ en > 3 maanden, schrikkeljaar, einde maand).
