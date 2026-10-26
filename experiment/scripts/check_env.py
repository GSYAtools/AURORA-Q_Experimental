"""Strict verification of the frozen software environment (paper Section 6.13).

Checks the Python version and the exact package versions fixed in the
manuscript, and can optionally verify the SHA-256 hashes of the two raw
DataSense files. Exits with status 1 if any requirement is not met, so that a
run cannot silently start on a different stack.

Usage:
    ~/.venvs/aurora-q/bin/python scripts/check_env.py [--hashes]
"""

import argparse
import hashlib
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.utils.config import (
    HASH_ATTACK,
    HASH_ATTACK_CSV,
    HASH_BENIGN,
    HASH_BENIGN_CSV,
    RAW_DIR,
    raw_file,
)
from src.utils.environment import collect_environment

REQUIRED_PYTHON = (3, 12)
REQUIRED_PACKAGES = {
    "qiskit": "2.5.1",
    "qiskit_aer": "0.17.2",
    "numpy": "2.5.1",
    "pandas": "3.0.5",
    "scipy": "1.18.0",
    "ortools": "9.15.6755",
    "matplotlib": "3.11.1",
}


def sha256(path, chunk_size=1 << 22):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hashes", action="store_true",
                        help="also verify the SHA-256 of the raw DataSense files")
    args = parser.parse_args()

    ok = True
    version = sys.version_info
    python_ok = version[:2] == REQUIRED_PYTHON
    print(f"Python {platform.python_version()} "
          f"({'OK' if python_ok else 'EXPECTED 3.12.x'})")
    ok = ok and python_ok

    for name, expected in REQUIRED_PACKAGES.items():
        try:
            module = __import__(name)
            found = getattr(module, "__version__", None)
        except Exception as exc:  # noqa: BLE001 - report whatever is missing
            found = f"MISSING ({exc})"
        status = "OK" if found == expected else f"EXPECTED {expected}"
        print(f"{name:<12} {found:<20} {status}")
        ok = ok and found == expected

    # Appendix A hashes identify the downloaded .tar.xz archives. The extracted
    # CSV files are tracked separately below; the archive hash can only be
    # verified when the original archive is available.
    archives = {
        "attack_samples_1sec.csv.tar.xz": HASH_ATTACK,
        "benign_samples_1sec.csv.tar.xz": HASH_BENIGN,
    }
    extracted = {
        "attack_samples_1sec.csv": HASH_ATTACK_CSV,
        "benign_samples_1sec.csv": HASH_BENIGN_CSV,
    }
    for name in extracted:
        path = raw_file(name)
        if not path.exists():
            print(f"raw file   {name:<20} NOT FOUND (searched {RAW_DIR} and "
                  f"{RAW_DIR.parents[1]})")
            ok = ok and not args.hashes
    if args.hashes:
        for name, expected in archives.items():
            path = raw_file(name)
            if not path.exists():
                print(f"archive    {name:<26} NOT AVAILABLE (cannot verify the "
                      f"Appendix A hash)")
                continue
            found = sha256(path)
            status = "OK" if found == expected else "HASH MISMATCH"
            print(f"sha256 {name:<26} {status}")
            if status != "OK":
                print(f"       found    {found}")
                print(f"       expected {expected}")
            ok = ok and status == "OK"
        for name, expected in extracted.items():
            path = raw_file(name)
            if not path.exists():
                continue
            found = sha256(path)
            status = "OK" if found == expected else "CHANGED"
            print(f"extracted  {name:<26} {status}")
            if status != "OK":
                print(f"       found    {found}")
                print(f"       recorded {expected}")
            ok = ok and status == "OK"

    print("\nExecution metadata:")
    for key, value in collect_environment().items():
        print(f"  {key}: {value}")

    if not ok:
        print("\nEnvironment does not match the frozen specification.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
