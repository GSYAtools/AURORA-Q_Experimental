"""Execution metadata recorded with every result file.

The manuscript (Section 6.13) requires the operating system, CPU, RAM and
Python patch version to be stored automatically rather than invented before the
run. This module collects them in a platform-independent way.
"""

import platform
import sys
from datetime import datetime, timezone


def collect_environment():
    """Return a JSON-serialisable snapshot of the execution environment."""
    ram_gb = None
    cpu_count = None
    try:
        import psutil

        ram_gb = round(psutil.virtual_memory().total / 1024 ** 3, 1)
        cpu_count = psutil.cpu_count(logical=True)
    except Exception:  # noqa: BLE001 - metadata must never break a run
        pass

    try:
        import numpy
        import pandas
        import qiskit
        import qiskit_aer
        import scipy

        packages = {
            "qiskit": qiskit.__version__,
            "qiskit_aer": qiskit_aer.__version__,
            "numpy": numpy.__version__,
            "pandas": pandas.__version__,
            "scipy": scipy.__version__,
        }
        try:
            import ortools

            packages["ortools"] = ortools.__version__
        except Exception:  # noqa: BLE001
            packages["ortools"] = "not installed"
    except Exception:  # noqa: BLE001
        packages = {}

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or platform.machine(),
        "cpu_count": cpu_count,
        "ram_gb": ram_gb,
        "python_version": sys.version.split()[0],
        "packages": packages,
    }
