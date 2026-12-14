"""DE MODBUS-REGISTERLIJST TUSSEN HMI EN REVPI (uit "HMI-revpi modbus register").

Dit is de enige plek waar adressen staan. De rest van de code gebruikt de namen.

Soorten (Modicon-notatie, zoals in het document):
    0x  coils             HMI -> PLC   aan/uit   commando's (knoppen)
    1x  discrete inputs   PLC -> HMI   aan/uit   status
    3x  input registers   PLC -> HMI   getal     status
    4x  holding registers HMI -> PLC   getal     variabelen en instellingen

Het nummer is het registernummer uit het document (1, 2, 3, ...).
Op de kabel wordt dat adres - ADRES_OFFSET (zie hmi/instellingen.py).

NOG VASTSTELLEN (geel in het document, geen adres):
    - resetknop (0x)                 -> hier voorlopig 51
    - error aanwezig in machine (1x) -> hier voorlopig 13
"""

from __future__ import annotations

# =============================================================================
#  0x  COMMANDO'S  (HMI -> PLC)
# =============================================================================

COILS = {
    # vulproces
    "vulproces_starten": 1,
    "vulproces_pauzeren": 2,  # alleen mogelijk als zakje is afgerond
    "vulproces_stoppen": 3,  # alleen mogelijk als zakje is afgerond
    # rol wisselen
    "rol_invoeren": 11,  # nieuwe rol invoeren tot gewenste lengte (knop ingedrukt houden)
    "rol_startpositie": 12,  # nieuwe rol in startpositie zetten
    "rol_uitwerpen": 13,  # rol uitwerpen t.b.v. rol wisselen
    # nieuw onderdeel toevoegen
    "test_oppakken": 21,  # onderdeel oppakken test uitvoeren
    "test_trillen": 22,  # test trillen uitvoeren
    # handmatig aansturen
    "x_heen": 31,
    "x_terug": 32,
    "y_heen": 33,
    "y_terug": 34,
    "z_heen": 35,  # tot max ingestelde druk in instellingen
    "z_terug": 36,
    "trilplaat_aan": 37,
    "magneet_aan": 38,
    "wisselsysteem_loskoppelen": 39,
    "trilplaat_op": 40,
    "ballon_uitblazen": 41,  # tot max ingestelde druk
    "ballon_vacuum": 42,
    "sealer_sluiten": 43,  # ingedrukt houden, anders blijft hij per ongeluk dicht en te warm
    "homeing_uitvoeren": 44,
    # reset noodstop of error
    "reset": 51,  # NOG VASTSTELLEN: geen adres in het document
}

# Puls-commando's: de HMI zet de coil op 1, de PLC voert het één keer uit en zet hem terug op 0.
# Alle andere coils zijn "vasthouden": actief zolang de HMI ze op 1 houdt.
PULS = {
    "vulproces_starten", "vulproces_pauzeren", "vulproces_stoppen",
    "rol_startpositie", "rol_uitwerpen",
    "test_oppakken", "test_trillen",
    "wisselsysteem_loskoppelen", "homeing_uitvoeren",
    "reset",
}


# =============================================================================
#  4x  VARIABELEN EN INSTELLINGEN  (HMI -> PLC)
# =============================================================================

AANTAL_BAKKEN = 8


def _per_bak(naam: str, eerste: int) -> dict[str, int]:
    return {f"{naam}_bak_{b}": eerste + b - 1 for b in range(1, AANTAL_BAKKEN + 1)}


HOLDING = {
    # vulproces (recept)
    **_per_bak("aantal", 1),  # aantal_bak_1 .. 8         = 1 .. 8
    **_per_bak("grijpertype", 21),  # grijpertype_bak_1 .. 8    = 21 .. 28
    **_per_bak("magneetkracht", 41),  # magneetkracht_bak_1 .. 8  = 41 .. 48
    **_per_bak("triltijd", 61),  # triltijd_bak_1 .. 8       = 61 .. 68
    "lengte_zakje": 81,  # lengte gebruikte zakje (invoer door gebruiker)
    "aantal_zakjes": 82,  # aantal te vullen zakjes
    # nieuw onderdeel toevoegen
    "nieuw_grijpertype": 91,
    "nieuw_magneetkracht": 92,
    "nieuw_triltijd": 95,
    # instellingen voor monteur: xyz
    "snelheid_x": 101,  # percentage
    "snelheid_y": 102,  # percentage
    "max_druk_z": 103,
    "max_druk_ballon": 104,
    "tijd_aandrukken_ballon": 105,
    # instellingen voor monteur: trilplaat
    "tijd_kiepen_trilplaat": 111,
    # instellingen voor monteur: zakjesvuller
    "tijd_dichtdrukken_zakje": 121,
    "zakje_uitrollen_pct": 122,  # hoeveel verder rolt zakje uit dan hij lang is (onder trechter)
    "zakje_oprollen_pct": 123,  # hoeveel verder rolt zakje op dan hij lang is (onder trechter)
    "afstand_tot_sealer": 124,  # afstand dat zakje uitrolt tot warmtesealer
    "afstand_tot_losgetrokken": 125,  # afstand dat zakje oprolt tot zakje is losgetrokken
    "tijd_blazen_zakje": 126,
    # instellingen voor monteur: grijper (plaats op wisselstation: 0, 1 of 2)
    "wisselplaats_magneet_1": 131,
    "wisselplaats_magneet_2": 132,
    "wisselplaats_ballon": 133,
}


# =============================================================================
#  1x  STATUS AAN/UIT  (PLC -> HMI)
# =============================================================================

DISCRETE = {
    # vulproces
    "vulprogramma_bezig": 1,
    "zakje_onder_trechter": 2,  # zakje aanwezig onder trechter
    # overig
    "homeing_bezig": 11,
    "noodstop_ingedrukt": 12,
    "error_aanwezig": 13,  # NOG VASTSTELLEN: geen adres in het document
    # nieuw onderdeel toevoegen
    "test_oppakken_bezig": 21,
    "test_trillen_bezig": 22,
    # handmatig
    "z_binnen_bereik_trilplaat": 31,  # niet kiepen
    "z_buiten_bereik": 32,  # tegen rand van bak bewegen
    "basisstand": 33,  # machine in basisstand (klaar om te beginnen)
}


# =============================================================================
#  3x  STATUS GETALLEN  (PLC -> HMI)
# =============================================================================

INPUT = {
    "tijd_bezig_uren": 1,  # tijd al bezig in vulproces
    "tijd_bezig_minuten": 2,
    "zakjes_te_gaan": 3,  # aantal zakjes nog te gaan in vulproces
    "grijpertype_op_z": 4,  # type grijper aanwezig op z-as
    "fout_lengte_zakje": 5,  # 1 = fout (misschien later per fout een aparte code)
    "fout_aantal_zakjes": 6,  # 1 = fout
}


TABELLEN = {"coils": COILS, "discrete": DISCRETE, "holding": HOLDING, "input": INPUT}
