"""Start script for RevPiPyLoad (RevPi Commander's "PLC program").

RevPiPyLoad starts a single .py file, so this adds src/ to the import path
and runs the normal entry point. Optional argument: the config file
(default config/machine.revpi.toml).

    python3 start_picker.py [config/machine.revpi.toml]
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = "config/machine.revpi.toml"

# Relative paths (config, recipes, logs) are relative to this folder,
# whatever working directory RevPiPyLoad starts us in.
os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, "src"))

from picker.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main(sys.argv[1:] or [DEFAULT_CONFIG])
