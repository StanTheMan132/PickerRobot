"""Vision: de vision-Pi telt de onderdelen op de trilplaat.

Verloop: start_telling() stuurt een SCAN; lees_telling() geeft elke cyclus
None tot het RESULT er is, en dan het getelde aantal. Alleen een OK-resultaat
met het juiste request-id telt; al het andere is een fout.
"""

from __future__ import annotations


def start_telling(ctx, profiel: str) -> None:
    c = ctx.cyclus
    c.ronde += 1
    c.vision_id = ctx.vision.request_scan(c.ronde, profiel)


def lees_telling(ctx, profiel: str) -> int | None:
    """Het getelde aantal, of None als er (nog) geen geldig resultaat is.

    Bij een fout antwoord wordt ctx.raise_fault() aangeroepen.
    """
    r = ctx.vision.poll()
    if r is None:
        return None
    if r.request_id != ctx.cyclus.vision_id:
        ctx.raise_fault("VISION_VERKEERD_ID", f"antwoord {r.request_id}, verwacht {ctx.cyclus.vision_id}")
        return None
    if r.status != "OK":
        ctx.raise_fault(f"VISION_{r.status}", f"request {r.request_id}")
        return None
    return r.counts.get(profiel, len(r.objects))


def timeout(ctx) -> float:
    return ctx.config.vision.timeout_s
