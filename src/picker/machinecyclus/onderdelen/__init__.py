"""De onderdelen van de machine, elk in een eigen file, als losse functies.

    assen.py      X/Y-portaal: naar home, naar een positie
    grijper.py    Z-as (omhoog/omlaag) en de elektromagneet
    trilplaat.py  trillen en kantelen
    vision.py     onderdelen laten tellen door de vision-Pi
    sealer.py     het zakje dichtsealen
    lamp.py       de signaallamp (rood/geel/groen)

Alle functies zijn niet-blokkerend: ze zetten een uitgang en keren meteen
terug. Of iets klaar is vraag je elke cyclus opnieuw (bijv. is_onder()).
De toestanden in toestanden.py gebruiken alleen deze functies.
"""
