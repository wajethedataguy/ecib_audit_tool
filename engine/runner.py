"""Central runner to discover and execute observation plugins.

Discovery
- Searches package `observations` for modules whose names start with "obs_" or "obs" and imports them dynamically.

Execution
- Calls `run(datasets, shared)` on each module and collects results.
- Provides failure isolation and optional parallel execution.

Returned value
- List[dict] where each dict is an observation result record.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from types import ModuleType
from typing import Any, Callable, Dict, Iterable, List, Optional

import pandas as pd

from _shared import SharedContext

# Only search the top-level observations package by default
DEFAULT_SEARCH_PKGS = ("observations",)


def _iter_observation_modules(pkgs: Iterable[str]) -> Iterable[ModuleType]:
    for pkg_name in pkgs:
        try:
            pkg = importlib.import_module(pkg_name)
        except Exception:
            continue
        # iterate submodules
        if hasattr(pkg, "__path__"):
            for finder, name, ispkg in pkgutil.iter_modules(
                pkg.__path__, pkg.__name__ + "."
            ):
                mod_name = name.split(".")[-1]
                if mod_name.startswith("obs_") or mod_name.startswith("obs"):
                    try:
                        mod = importlib.import_module(name)
                        yield mod
                    except Exception:
                        # skip modules that fail to import
                        pkg_logger = SharedContext().logger
                        pkg_logger.exception(
                            "Failed to import observation module %s", name
                        )
                        continue


def _call_run(
    mod: ModuleType,
    datasets: Dict[str, pd.DataFrame],
    shared: SharedContext,
    months_data: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    # Find callable run in module
    run_fn: Optional[Callable[..., Any]] = getattr(mod, "run", None)
    if not callable(run_fn):
        shared.logger.warning(
            "Module %s has no callable 'run' - skipping", mod.__name__
        )
        return []

    # Try different signatures for compatibility
    try:
        # Preferred signature: run(datasets, shared, months_data=None)
        sig = inspect.signature(run_fn)
        params = sig.parameters
        if len(params) == 3:
            res = run_fn(datasets, shared, months_data)
        elif len(params) == 2:
            res = run_fn(datasets, shared)
        else:
            # best-effort: call with datasets only
            res = run_fn(datasets)
    except TypeError:
        # fallback: try with two args
        try:
            res = run_fn(datasets, shared)
        except Exception as exc:  # noqa: BLE001 - we log and convert
            shared.logger.exception(
                "Observation %s failed during run call", mod.__name__
            )
            return [
                {
                    "observation": getattr(mod, "__name__", "unknown"),
                    "loan_id": "",
                    "details": f"Observation raised: {exc}",
                    "severity": "CRITICAL",
                }
            ]
    except Exception as exc:
        shared.logger.exception("Observation %s raised unexpected error", mod.__name__)
        return [
            {
                "observation": getattr(mod, "__name__", "unknown"),
                "loan_id": "",
                "details": f"Observation raised: {exc}",
                "severity": "CRITICAL",
            }
        ]

    # Normalize returned value to list[dict]
    out: List[Dict[str, Any]] = []
    if res is None:
        return out
    if isinstance(res, list):
        for item in res:
            if isinstance(item, dict):
                out.append(item)
            else:
                out.append(
                    {
                        "observation": getattr(mod, "__name__", "unknown"),
                        "loan_id": "",
                        "details": str(item),
                    }
                )
    elif hasattr(res, "to_dict") and callable(getattr(res, "to_dict")):
        # pandas DataFrame or Series
        try:
            df = pd.DataFrame(res)
            for _, row in df.iterrows():
                out.append({k: row.get(k) for k in df.columns})
        except Exception:
            out.append(
                {
                    "observation": getattr(mod, "__name__", "unknown"),
                    "loan_id": "",
                    "details": str(res),
                }
            )
    elif isinstance(res, pd.DataFrame):
        for _, row in res.iterrows():
            out.append(row.to_dict())
    else:
        out.append(
            {
                "observation": getattr(mod, "__name__", "unknown"),
                "loan_id": "",
                "details": str(res),
            }
        )

    return out


def _discover(pkgs: Optional[Iterable[str]] = None) -> List[ModuleType]:
    pkgs = pkgs or DEFAULT_SEARCH_PKGS
    mods: List[ModuleType] = []
    for m in _iter_observation_modules(pkgs):
        mods.append(m)
    return mods


def run_all_observations(
    datasets: Dict[str, pd.DataFrame],
    shared: Optional[SharedContext] = None,
    months_data: Optional[Dict[str, Any]] = None,
    pkgs: Optional[Iterable[str]] = None,
    modules: Optional[List[ModuleType]] = None,
) -> List[Dict[str, Any]]:
    """Discover and execute all observation plugins.

    If `modules` is provided it will be used directly (pre-loaded or adapter wrappers).

    Returns a flat list of result dicts.
    """
    shared = shared or SharedContext()
    pkgs = pkgs or DEFAULT_SEARCH_PKGS

    # Support passing pre-loaded modules (e.g. legacy-adapted wrappers)
    if modules is not None:
        mods = modules
    else:
        mods = _discover(pkgs)

    shared.logger.info("Discovered %d observation modules", len(mods))

    enabled = shared.config.get("enabled_observations")
    to_run = []
    for m in mods:
        name = getattr(m, "__name__", "")
        short = name.split(".")[-1]
        if enabled and short not in enabled:
            shared.logger.debug("Observation %s disabled by config", short)
            continue
        to_run.append(m)

    results: List[Dict[str, Any]] = []
    parallel = bool(shared.config.get("parallel", True))
    max_workers = int(shared.config.get("max_workers", 4))

    if parallel and len(to_run) > 1:
        shared.logger.info(
            "Running %d observations in parallel (max_workers=%d)",
            len(to_run),
            max_workers,
        )
        with ThreadPoolExecutor(max_workers=max_workers) as exe:
            futures = {
                exe.submit(_call_run, mod, datasets, shared, months_data): mod
                for mod in to_run
            }
            for fut in as_completed(futures):
                mod = futures[fut]
                try:
                    res = fut.result()
                except Exception as exc:  # noqa: BLE001 - capture executor errors
                    shared.logger.exception(
                        "Observation %s failed in executor", mod.__name__
                    )
                    results.append(
                        {
                            "observation": getattr(mod, "__name__", "unknown"),
                            "loan_id": "",
                            "details": f"Executor failure: {exc}",
                            "severity": "CRITICAL",
                        }
                    )
                else:
                    results.extend(res)
    else:
        shared.logger.info("Running %d observations sequentially", len(to_run))
        for mod in to_run:
            start = time.time()
            try:
                res = _call_run(mod, datasets, shared, months_data)
            except Exception as exc:
                shared.logger.exception("Observation %s failed", mod.__name__)
                results.append(
                    {
                        "observation": getattr(mod, "__name__", "unknown"),
                        "loan_id": "",
                        "details": f"Failure: {exc}",
                        "severity": "CRITICAL",
                    }
                )
            else:
                elapsed = time.time() - start
                shared.logger.info(
                    "Finished %s in %.2fs, produced %d rows",
                    getattr(mod, "__name__", ""),
                    elapsed,
                    len(res),
                )
                results.extend(res)

    return results
