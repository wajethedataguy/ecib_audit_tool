# Lightweight observations package loader
# Provides a single entry-point used by the engine to load legacy observation plugins.

from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType
from typing import List


def load_observations() -> List[ModuleType]:
    """Dynamically import all modules in this package whose names start with "obs_" or "obs".

    Returns a list of imported module objects. Import failures are ignored but printed
    to stdout for debug visibility.
    """
    mods: List[ModuleType] = []
    pkg_name = __name__
    # Iterate package modules
    if hasattr(__path__, "__iter__"):
        for finder, fullname, ispkg in pkgutil.iter_modules(__path__, pkg_name + "."):
            short = fullname.split(".")[-1]
            if short.startswith("obs_") or short.startswith("obs"):
                try:
                    mod = importlib.import_module(fullname)
                    mods.append(mod)
                except Exception as exc:  # pragma: no cover - best-effort loader
                    # Print minimal debug info rather than raising so callers can fallback
                    print(f"Failed to import observation module {fullname}: {exc}")
                    continue
    return mods
