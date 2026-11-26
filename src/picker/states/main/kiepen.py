from picker.engine import State

TILT_TIMEOUT_S = 5.0  # TODO: from config
DUMP_TIME_S = 1.0  # time the plate stays tilted so everything slides into the bag


class Kiepen(State):
    """Tilt the plate into the bag once the bag module has a bag open.

    Phases: wait for bag -> tilt -> plate leaves level -> dump time -> tilt back
    -> plate level again -> next part type. Each wait for the plate has a timeout.
    """

    name = "KIEPEN"
    targets = frozenset({"BIJVOEREN", "GEREED"})

    def entry(self, ctx):
        self.phase = "WACHT_ZAK"
        self.since = 0.0

    def _go(self, phase, t):
        self.phase = phase
        self.since = t

    def do(self, ctx, t):
        plate = ctx.devices.plate
        elapsed = t - self.since

        if self.phase == "WACHT_ZAK":
            if ctx.bag_ready:
                plate.tilt(True)
                ctx.bag_has_parts = True
                self._go("KANTELEN", t)
            return None

        if self.phase == "KANTELEN":
            if not plate.is_level():
                self._go("LEGEN", t)
            elif elapsed > TILT_TIMEOUT_S:
                ctx.raise_fault("KIEP_TIMEOUT", "plate did not tilt")
            return None

        if self.phase == "LEGEN":
            # TODO: check the plate is empty (vision) before tilting back
            if elapsed >= DUMP_TIME_S:
                plate.tilt(False)
                self._go("TERUG", t)
            return None

        # TERUG
        if not plate.is_level():
            if elapsed > TILT_TIMEOUT_S:
                ctx.raise_fault("KIEP_TIMEOUT", "plate did not return to level")
            return None
        return self._next_part(ctx)

    def _next_part(self, ctx):
        ctx.h = 0
        ctx.s = 0
        ctx.part_index += 1
        if ctx.part_index < len(ctx.recipe.items):
            return "BIJVOEREN"
        # last part type: this bag is full
        ctx.part_index = 0
        ctx.bag_filled = True
        ctx.sets_done += 1
        return "GEREED" if ctx.sets_done >= ctx.sets_total else "BIJVOEREN"
