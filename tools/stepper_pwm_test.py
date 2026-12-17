"""Turn a CL57Y stepper with the RevPi DIO's hardware PWM.

The DIO generates the step pulses itself: every PWM period is one pulse on
PUL, so the motor turns at (PWM frequency / pulses per rev) rev/s with no
timing jitter from Python. Python only switches the PWM on and off, sets DIR
and ENA, and times how long the motor runs.

Sequence: disable then enable the driver (clears a latched alarm), wait for
it to start, run forward for --seconds,
pause, run backward for --seconds (skip with --no-reverse), driver off.
Ctrl+C or a stop from RevPi Commander always ends with PWM 0 and driver off.

piCtory setup (DIO -> Memory values), then save and reset the driver
(`sudo piTest -x` or reboot):
  OutputPWMActive     bit of the PUL output set, e.g. O_12 -> bit 11 -> 2048
  OutputPWMFrequency  1 = 40 Hz, 2 = 80 Hz, 4 = 160 Hz, 5 = 200 Hz, 10 = 400 Hz
                      (the only frequencies the DIO offers, shared by all outputs)

Speed: frequency / CL57Y microstep setting (SW5-SW8, default 400 pulses/rev).
400 Hz at 400 pulses/rev = 1 rev/s = 60 rpm, the fastest the DIO can go.

    python3 tools/stepper_pwm_test.py                      on the RevPi
    python tools/stepper_pwm_test.py --procimg pictory/sim.img --rsc pictory/sim.rsc
                                                           against the Commander sim
"""

from __future__ import annotations

import argparse
import signal
import sys
import time
from typing import Callable, Protocol

# --- Defaults (RevPiPyLoad starts this without arguments) --------------------

PUL_OUTPUT = "O_12"  # CL57Y PU+ (PU- to 0 V)
DIR_OUTPUT = "O_13"  # CL57Y DR+
ENA_OUTPUT = "O_14"  # CL57Y MF+; None if not wired
ENA_ACTIVE_LOW = True  # CL57Y: MF energised = motor free, so output OFF = driver on
PULSES_PER_REV = 400  # CL57Y SW5-SW8 setting
RUN_SECONDS = 2.0  # per direction
DUTY_PERCENT = 50  # pulse width; DIO resolution is 1-10 % depending on frequency
ALARM_RESET_S = 0.5  # driver disabled this long at the start: MF clears a latched alarm
DRIVER_STARTUP_S = 1.0  # closed-loop driver ignores pulses right after enable
DIR_SETUP_S = 0.05  # CL57Y needs >125 us; the process image adds a bus cycle on top
PAUSE_S = 1.0  # stand still between directions

# OutputPWMFrequency memory value -> Hz (value x 40 Hz; also the duty resolution in %).
PWM_FREQ_HZ = {1: 40, 2: 80, 4: 160, 5: 200, 10: 400}


# --- Pure helpers ------------------------------------------------------------


def output_number(name: str) -> int:
    """'O_12' -> 12."""
    prefix, _, num = name.partition("_")
    if prefix != "O" or not num.isdigit() or not 1 <= int(num) <= 14:
        raise ValueError(f"not a DIO output: {name!r} (expected O_1 .. O_14)")
    return int(num)


def pwm_name(output: str) -> str:
    """'O_12' -> 'PWM_12', the duty-cycle byte for that output."""
    return f"PWM_{output_number(output)}"


def check_pwm_config(pul_output: str, pwm_active: int, freq_value: int) -> tuple[int | None, list[str]]:
    """Return (frequency in Hz or None, problems) for the piCtory memory values."""
    problems = []
    bit = output_number(pul_output) - 1
    if not pwm_active >> bit & 1:
        problems.append(
            f"PWM is not active on {pul_output}: OutputPWMActive = {pwm_active}, "
            f"bit {bit} must be set (add {1 << bit})"
        )
    freq = PWM_FREQ_HZ.get(freq_value)
    if freq is None:
        problems.append(f"unknown OutputPWMFrequency value {freq_value} (expected one of {sorted(PWM_FREQ_HZ)})")
    return freq, problems


# --- I/O ---------------------------------------------------------------------


class Outputs(Protocol):
    def write(self, name: str, value: int | bool) -> None: ...
    def flush(self) -> None: ...


class RevPiOutputs:
    """Process image without autorefresh: nothing reaches the terminals until flush()."""

    def __init__(self, procimg: str | None = None, configrsc: str | None = None) -> None:
        import revpimodio2

        kwargs = {}
        if procimg:
            kwargs["procimg"] = procimg
        if configrsc:
            kwargs["configrsc"] = configrsc
        self.rpi = revpimodio2.RevPiModIO(autorefresh=False, **kwargs)
        self.rpi.readprocimg()

    def names(self) -> set[str]:
        return {io.name for io in self.rpi.io}

    def configured(self, name: str) -> int:
        """Value piCtory has stored for a memory variable."""
        return int(self.rpi.io[name].defaultvalue)

    def live(self, name: str) -> int:
        return int(self.rpi.io[name].value)

    def write(self, name: str, value: int | bool) -> None:
        self.rpi.io[name].value = value

    def flush(self) -> None:
        self.rpi.writeprocimg()

    def close(self) -> None:
        self.rpi.exit()


# --- Motor -------------------------------------------------------------------


class PwmStepper:
    def __init__(
        self,
        out: Outputs,
        pul: str,
        direction: str,
        enable: str | None,
        *,
        enable_active_low: bool = True,
        duty: int = 50,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not 0 < duty < 100:
            raise ValueError("duty must be between 1 and 99 %")
        self.out = out
        self.pwm = pwm_name(pul)
        self.dir = direction
        self.ena = enable
        self.enable_active_low = enable_active_low
        self.duty = duty
        self._sleep = sleep

    def _set(self, name: str, value: int | bool) -> None:
        self.out.write(name, value)
        self.out.flush()

    def enable(self, on: bool) -> None:
        if self.ena:
            self._set(self.ena, on != self.enable_active_low)

    def stop(self) -> None:
        self._set(self.pwm, 0)

    def off(self) -> None:
        """Safe state: no pulses, driver disabled. Always allowed."""
        self.out.write(self.pwm, 0)
        if self.ena:
            self.out.write(self.ena, self.enable_active_low)
        self.out.flush()

    def run(self, forward: bool, seconds: float) -> None:
        """Set DIR, let it settle, pulse for ``seconds``, stop."""
        self._set(self.dir, forward)
        self._sleep(DIR_SETUP_S)
        self._set(self.pwm, self.duty)
        try:
            self._sleep(seconds)
        finally:
            self.stop()


def run_sequence(motor: PwmStepper, seconds: float, reverse: bool, sleep: Callable[[float], None] = time.sleep) -> None:
    try:
        # Disable, then enable: the CL57Y clears a latched alarm (e.g. position
        # overtolerance) when MF releases the motor.
        print("reset: driver off/on")
        motor.enable(False)
        sleep(ALARM_RESET_S)
        motor.enable(True)
        sleep(DRIVER_STARTUP_S)
        print(f"forward {seconds:g} s")
        motor.run(True, seconds)
        if reverse:
            sleep(PAUSE_S)
            print(f"backward {seconds:g} s")
            motor.run(False, seconds)
            sleep(PAUSE_S)
    finally:
        motor.off()
        print("PWM 0, driver off")


# --- Entry point -------------------------------------------------------------


def _parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--procimg", help="simulator process image (Commander sim)")
    p.add_argument("--rsc", help="simulator piCtory config (.rsc)")
    p.add_argument("--seconds", type=float, default=RUN_SECONDS, help="run time per direction")
    p.add_argument("--duty", type=int, default=DUTY_PERCENT, help="pulse width in %%")
    p.add_argument("--pulses-per-rev", type=int, default=PULSES_PER_REV, help="CL57Y microstep setting")
    p.add_argument("--pul", default=PUL_OUTPUT)
    p.add_argument("--dir", default=DIR_OUTPUT)
    p.add_argument("--ena", default=ENA_OUTPUT, help="'none' if not wired")
    p.add_argument("--ena-active-high", action="store_true", help="driver on when ENA output is ON")
    p.add_argument("--no-reverse", action="store_true", help="only run forward")
    args = p.parse_args(argv)
    if args.ena and args.ena.lower() == "none":
        args.ena = None
    return args


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    sim = bool(args.procimg or args.rsc)

    # RevPi Commander stops the program with SIGTERM: turn it into an exception
    # so the finally blocks put the outputs in the safe state.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))

    out = RevPiOutputs(args.procimg, args.rsc)
    try:
        needed = [pwm_name(args.pul), args.dir, "OutputPWMActive", "OutputPWMFrequency"]
        if args.ena:
            needed.append(args.ena)
        missing = [n for n in needed if n not in out.names()]
        if missing:
            print(f"not in the piCtory config: {', '.join(missing)}")
            return 2

        freq, problems = check_pwm_config(
            args.pul, out.configured("OutputPWMActive"), out.configured("OutputPWMFrequency")
        )
        if not sim:
            for name in ("OutputPWMActive", "OutputPWMFrequency"):
                if out.live(name) != out.configured(name):
                    problems.append(
                        f"{name}: piCtory says {out.configured(name)}, module runs with {out.live(name)}; "
                        "reset the driver (sudo piTest -x)"
                    )
        for msg in problems:
            print(("WARNING (sim): " if sim else "ERROR: ") + msg)
        if problems and not sim:
            return 2

        if freq:
            rev_s = freq / args.pulses_per_rev
            print(
                f"PWM {freq} Hz on {args.pul}, {args.pulses_per_rev} pulses/rev -> "
                f"{rev_s:.3f} rev/s ({rev_s * 60:.1f} rpm), "
                f"~{freq * args.seconds:.0f} pulses ({rev_s * args.seconds:.2f} rev) per direction"
            )

        motor = PwmStepper(
            out, args.pul, args.dir, args.ena, enable_active_low=not args.ena_active_high, duty=args.duty
        )
        run_sequence(motor, args.seconds, reverse=not args.no_reverse)
    except KeyboardInterrupt:
        print("stopped")
    finally:
        out.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
