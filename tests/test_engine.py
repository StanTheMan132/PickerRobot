import pytest

from picker.engine import GlobalCheck, State, StateMachine, TransitionError


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class Rec(State):
    """Test state that records calls and returns a scripted next state."""

    def __init__(self, name, targets=(), log=None):
        self.name = name
        self.targets = frozenset(targets)
        self.log = log if log is not None else []
        self.next = None
        self.t_seen = []

    def entry(self, ctx):
        self.log.append(f"{self.name}.entry")

    def do(self, ctx, t):
        self.t_seen.append(t)
        self.log.append(f"{self.name}.do")
        return self.next

    def exit(self, ctx):
        self.log.append(f"{self.name}.exit")


def make(states, initial="A", checks=(), clock=None):
    return StateMachine("m", states, initial, list(checks), clock or FakeClock())


def test_first_tick_enters_initial_state():
    log = []
    a = Rec("A", log=log)
    sm = make([a])
    sm.tick(None)
    assert sm.current.name == "A"
    assert log == ["A.entry"]


def test_do_return_switches_state_and_calls_exit_entry():
    log = []
    a, b = Rec("A", {"B"}, log), Rec("B", log=log)
    sm = make([a, b])
    sm.tick(None)
    a.next = "B"
    sm.tick(None)
    assert sm.current.name == "B"
    assert log == ["A.entry", "A.do", "A.exit", "B.entry"]


def test_do_receives_seconds_in_state():
    clock = FakeClock()
    a = Rec("A")
    sm = make([a], clock=clock)
    sm.tick(None)
    clock.now = 2.5
    sm.tick(None)
    assert a.t_seen == [2.5]


def test_time_in_state_resets_on_transition():
    clock = FakeClock()
    a, b = Rec("A", {"B"}), Rec("B")
    sm = make([a, b], clock=clock)
    sm.tick(None)
    clock.now = 5.0
    a.next = "B"
    sm.tick(None)
    sm.tick(None)
    assert b.t_seen == [0.0]
    assert sm.time_in_state == 0.0


def test_target_not_in_targets_raises():
    a, c = Rec("A", {"B"}), Rec("C")
    b = Rec("B")
    sm = make([a, b, c])
    sm.tick(None)
    a.next = "C"
    with pytest.raises(TransitionError):
        sm.tick(None)


def test_unknown_initial_or_target_raises_at_construction():
    with pytest.raises(TransitionError):
        make([Rec("A")], initial="X")
    with pytest.raises(TransitionError):
        make([Rec("A", {"NOPE"})])
    with pytest.raises(TransitionError):
        make([Rec("A")], checks=[GlobalCheck("NOPE", lambda c: True)])
    with pytest.raises(TransitionError):
        make([Rec("A"), Rec("A")])


def test_one_transition_per_tick():
    log = []
    a, b = Rec("A", {"B"}, log), Rec("B", {"A"}, log)
    sm = make([a, b])
    sm.tick(None)
    a.next = "B"
    sm.tick(None)
    assert "B.do" not in log


def _safe_machine(clock=None):
    log = []
    states = {
        n: Rec(n, {"HOMEN"} if n != "HOMEN" else set(), log)
        for n in ["A", "NOODSTOP", "FOUT", "GESTOPT", "HOMEN"]
    }
    flags = {"estop": False, "fault": False, "stop": False}
    checks = [
        GlobalCheck("NOODSTOP", lambda c: flags["estop"]),
        GlobalCheck("FOUT", lambda c: flags["fault"]),
        GlobalCheck("GESTOPT", lambda c: flags["stop"]),
    ]
    sm = make(list(states.values()), "A", checks, clock)
    sm.tick(None)
    return sm, states, flags, log


def test_global_check_overrides_do():
    sm, states, flags, log = _safe_machine()
    flags["fault"] = True
    sm.tick(None)
    assert sm.current.name == "FOUT"
    assert "A.do" not in log


def test_global_check_skipped_when_already_in_target():
    sm, states, flags, log = _safe_machine()
    flags["fault"] = True
    sm.tick(None)
    sm.tick(None)
    assert sm.current.name == "FOUT"
    assert log[-1] == "FOUT.do"


def test_lower_check_cannot_leave_higher_safe_state():
    sm, states, flags, log = _safe_machine()
    flags["fault"] = True
    sm.tick(None)
    flags["stop"] = True
    sm.tick(None)
    assert sm.current.name == "FOUT"


def test_fault_cannot_leave_noodstop():
    sm, states, flags, log = _safe_machine()
    flags["estop"] = True
    sm.tick(None)
    flags["estop"] = False
    flags["fault"] = True
    sm.tick(None)
    assert sm.current.name == "NOODSTOP"


def test_higher_check_overrides_lower_safe_state():
    sm, states, flags, log = _safe_machine()
    flags["stop"] = True
    sm.tick(None)
    assert sm.current.name == "GESTOPT"
    flags["estop"] = True
    sm.tick(None)
    assert sm.current.name == "NOODSTOP"


def test_safe_state_left_only_via_its_do():
    sm, states, flags, log = _safe_machine()
    flags["fault"] = True
    sm.tick(None)
    flags["fault"] = False
    states["FOUT"].next = "HOMEN"
    sm.tick(None)
    assert sm.current.name == "HOMEN"


def test_function_state_calls_functions():
    from picker.engine import FunctionState

    log = []
    a = FunctionState("A", {"B"}, do=lambda c, t: "B", entry=lambda c: log.append("in A"), exit=lambda c: log.append("out A"))
    b = FunctionState("B", set())
    sm = make([a, b])
    sm.tick(None)
    sm.tick(None)
    assert sm.current.name == "B"
    assert log == ["in A", "out A"]
    sm.tick(None)  # B has no do: stays
    assert sm.current.name == "B"
