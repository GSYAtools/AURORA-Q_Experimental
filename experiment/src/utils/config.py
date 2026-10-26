from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"

# The raw DataSense files are large and may be kept outside data/raw when the
# project is synchronised through a cloud folder. Resolve them by name so that
# both layouts work.
_RAW_CANDIDATE_DIRS = (RAW_DIR, ROOT)


def raw_file(name):
    """Return the path of a raw input file, searching the known layouts."""
    for directory in _RAW_CANDIDATE_DIRS:
        candidate = directory / name
        if candidate.exists():
            return candidate
    return RAW_DIR / name
PROCESSED_DIR = DATA_DIR / "processed"
RESULTS_DIR = ROOT / "results"
SCRIPTS_DIR = ROOT / "scripts"

# Source hashes as in paper (Appendix A). These identify the downloaded
# .tar.xz archives, not the extracted CSV files.
HASH_ATTACK = "bad2b718c3575c3b673255abf8dc2e18e9c16eba1e56a0f6fda91f97f5cf3c4c"
HASH_BENIGN = "1465fee335e433fdfaf92bba48088f83dfb6d529f786377cd547967bdabbbe44"

# SHA-256 of the extracted CSV files actually consumed by the risk compiler.
# Recorded for traceability of this reproduction; they are not the archive
# hashes published in the manuscript.
HASH_ATTACK_CSV = "10beb6300276efb6ea61689663f45fa3944e835ec994259aa9cd4b169c98de18"
HASH_BENIGN_CSV = "32d75dd79a8a437b54c2f7112c8c1e9ffd9116f12516226c30e5714da0ae4db7"

# KRI features
KRI_V_FEATURE = "network_packets_all_count"
KRI_S_FEATURES = ["network_ports_all_count", "network_ips_all_count", "network_protocols_all_count"]
KRI_D_FEATURES = ["network_fragmentation-score", "network_tcp-flags-syn_count", "network_tcp-flags-rst_count"]

# QUBO params
QUBO_PRECISION = 6
PENALTY = 2.0
OBJ_WEIGHTS_MAIN = (0.60, 0.25, 0.15)  # coverage, overlap, burden
OBJ_WEIGHTS_SENS1 = (0.75, 0.15, 0.10)  # coverage dominant
OBJ_WEIGHTS_SENS2 = (0.50, 0.25, 0.25)  # balanced

# QAOA
QAOA_SEEDS = list(range(260813, 260813 + 10))
SA_SEEDS = list(range(261813, 261813 + 30))
NEAR_OPT_TOL = 0.01
