import numpy as np

from .controls import CONTROL_ORDER

# Raw applicability matrix A.
# Rows are risk identifiers R1-R21 in manuscript order.
# Columns are the numeric control identifiers C1-C16, matching the two tables
# of Appendix A. They are NOT stored in CONTROL_ORDER. The frozen inclusion
# order is applied by get_normalized_m() before any prefix is taken.
# C13 has 0.2 only for infrastructure scenarios with broker (R1, R2, R6, R17).

NUMERIC_ORDER = tuple(f"C{i}" for i in range(1, 17))

if len(CONTROL_ORDER) != 16 or set(CONTROL_ORDER) != set(NUMERIC_ORDER):
    raise ValueError("CONTROL_ORDER must be a permutation of C1..C16")

# Position of each frozen-order control in the numeric columns of RAW_A.
COLUMNS_FROZEN_ORDER = tuple(NUMERIC_ORDER.index(cid) for cid in CONTROL_ORDER)
RAW_A = [
    # R1 Brute force, core_infrastructure
    [1,1,1,1,0,0,1,1,1,0,0,0,0.2,0,0,1],
    # R2 DDoS, core_infrastructure
    [1,1,1,1,1,0,0,0,0,0,0,0,0.2,0,0,1],
    # R3 DDoS, industrial_sensors
    [1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,1],
    # R4 DDoS, cameras
    [1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,1],
    # R5 DDoS, smart_plug_groups
    [1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,1],
    # R6 DoS, core_infrastructure
    [1,1,1,1,0,0,0,0,0,0,0,0,0.2,0,0,1],
    # R7 DoS, industrial_sensors
    [1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,1],
    # R8 DoS, cameras
    [1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,1],
    # R9 DoS, smart_plug_groups
    [1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,1],
    # R10 Malware, core_infrastructure
    [1,1,0,1,0,0,0,0,1,1,1,1,0,0,1,1],
    # R11 Malware, industrial_sensors
    [1,1,0,1,0,0,0,0,1,1,1,1,0,0,1,1],
    # R12 Malware, cameras
    [1,1,0,1,0,0,0,0,1,1,1,1,0,0,1,1],
    # R13 MITM, core_infrastructure
    [1,1,0,1,1,1,1,0,0,0,0,0,0,0,0,1],
    # R14 MITM, industrial_sensors
    [1,1,0,1,1,1,1,0,0,0,0,0,0,0,0,1],
    # R15 MITM, cameras
    [1,1,0,1,1,1,1,0,0,0,0,0,0,0,0,1],
    # R16 MITM, smart_plug_groups
    [1,1,0,1,1,1,1,0,0,0,0,0,0,0,0,1],
    # R17 Reconnaissance, core_infrastructure
    [1,1,0,1,0,0,0,0,1,0,0,0,0.2,0,0,1],
    # R18 Reconnaissance, industrial_sensors
    [1,1,0,1,0,0,0,0,1,0,0,0,0,0,0,1],
    # R19 Reconnaissance, cameras
    [1,1,0,1,0,0,0,0,1,0,0,0,0,0,0,1],
    # R20 Reconnaissance, smart_plug_groups
    [1,1,0,1,0,0,0,0,1,0,0,0,0,0,0,1],
    # R21 Web, core_infrastructure
    [1,1,0,1,0,0,1,0,1,1,0,0,0,1,0,1],
]

def get_normalized_m(n_controls=None):
    """Return the row-normalised applicability matrix in frozen control order.

    RAW_A stores columns in numeric C1..C16 order, as in Appendix A. The
    optimiser indexes variables in CONTROL_ORDER, so the columns are reordered
    here before any prefix is selected. When n_controls is given, the prefix is
    taken from the frozen order, not from the numeric identifiers.
    """
    A = np.asarray(RAW_A, dtype=float)
    if A.shape != (21, 16):
        raise ValueError(f"RAW_A must have shape (21, 16), got {A.shape}")

    row_sums = A.sum(axis=1, keepdims=True)
    row_sums = np.where(row_sums == 0, 1.0, row_sums)
    M = A / row_sums

    # Reorder first, truncate second. Doing it the other way round would build
    # the wrong nested benchmark instances (e.g. C1..C6 for n=6).
    M = M[:, COLUMNS_FROZEN_ORDER]

    if n_controls is not None:
        if not 1 <= n_controls <= 16:
            raise ValueError(f"n_controls must be in 1..16, got {n_controls}")
        M = M[:, :n_controls]
    return M
