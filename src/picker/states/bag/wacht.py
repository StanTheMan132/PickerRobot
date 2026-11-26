from picker.engine import State


class ZakWacht(State):
    """Bag module idle. TODO: replace with the real bag states."""

    name = "ZAK_WACHT"
    targets = frozenset()

    def do(self, ctx, t):
        return None
