"""
Observation plug-in loader.

Scans this package directory for files matching obs_*.py (sorted numerically)
and returns them as a list of modules.  Each module must expose:

    OBSERVATION_ID   str   e.g. "OBS-01"
    LABEL            str   e.g. "Obs1-Restructuring"
    DESCRIPTION      str   one-line description
    CROSS_MONTH_ONLY bool  True  → called once with all_datasets after all months load
                           False → called once per month with single month's datasets

    run(datasets, exc, months_data=None, **kwargs) -> None

Adding a new observation:
    1. Copy any existing obs_*.py file into this folder.
    2. Rename it obs_XX_<name>.py (XX = two-digit number).
    3. Update OBSERVATION_ID, LABEL, DESCRIPTION, and the run() body.
    4. The engine will pick it up automatically on the next run.
"""

import importlib.util
import sys
from pathlib import Path


def load_observations() -> list:
    """
    Return a list of loaded observation modules, sorted by filename.
    Each module has a callable run(datasets, exc, months_data=None, **kwargs).
    """
    obs_dir = Path(__file__).parent
    modules = []

    for path in sorted(obs_dir.glob("obs_*.py")):
        module_name = f"observations.{path.stem}"
        if module_name in sys.modules:
            modules.append(sys.modules[module_name])
            continue
        spec = importlib.util.spec_from_file_location(module_name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = mod
        spec.loader.exec_module(mod)
        modules.append(mod)

    return modules
