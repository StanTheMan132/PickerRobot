"""Check the link with the RevPi Commander simulator.

Blinks one output for 10 seconds. Watch it toggle in Commander's I/O view.

    python tools/sim_check.py --procimg pictory/sim.img --rsc pictory/sim.rsc --output O_1
"""

import argparse

import revpimodio2


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--procimg", required=True, help="process image file used by the simulator")
    p.add_argument("--rsc", required=True, help="piCtory configuration (.rsc)")
    p.add_argument("--output", default="O_1", help="output to blink")
    p.add_argument("--cycletime", type=int, default=50, help="cycle time in ms")
    args = p.parse_args()

    rpi = revpimodio2.RevPiModIO(autorefresh=True, procimg=args.procimg, configrsc=args.rsc)
    io = rpi.io[args.output]
    cycles_per_second = 1000 // args.cycletime
    total = 10 * cycles_per_second
    count = 0

    def cycle(ct):
        nonlocal count
        count += 1
        if count % cycles_per_second == 0:
            io.value = not io.value
            print(f"{args.output} = {io.value}")
        if count >= total:
            io.value = False
            return True  # any non-None value ends the cycleloop
        return None

    try:
        rpi.cycleloop(cycle, cycletime=args.cycletime)
    finally:
        rpi.exit()


if __name__ == "__main__":
    main()
