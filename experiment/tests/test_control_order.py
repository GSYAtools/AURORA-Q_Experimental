"""Regression checks for the frozen control order.

These tests run with the standard library only:

    ~/.venvs/aurora-q/bin/python tests/test_control_order.py

They catch the two mistakes that affected the preliminary run:
  1. treating the numeric columns of RAW_A as if they were CONTROL_ORDER;
  2. truncating the numeric columns before reordering them.
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.optimization.controls import CONTROL_ORDER
from src.optimization.mapping import COLUMNS_FROZEN_ORDER, RAW_A, get_normalized_m
from src.optimization.qubo_builder import QUBOBuilder
from src.utils.config import PROCESSED_DIR
from src.utils.mappings import RISK_SCENARIOS


def _numeric_normalised():
    a = np.asarray(RAW_A, dtype=float)
    return a / a.sum(axis=1, keepdims=True)


def test_frozen_prefix():
    assert CONTROL_ORDER[:6] == ["C2", "C16", "C1", "C4", "C9", "C13"]
    m = get_normalized_m(6)
    assert m.shape == (21, 6)
    assert np.allclose(m, get_normalized_m()[:, :6])


def test_columns_are_reordered_before_truncation():
    expected = [1, 15, 0, 3, 8, 12, 2, 6, 4, 9, 7, 13, 5, 11, 14, 10]
    assert list(COLUMNS_FROZEN_ORDER) == expected

    numeric = _numeric_normalised()
    frozen = get_normalized_m()
    assert frozen.shape == (21, 16)
    assert np.allclose(frozen, numeric[:, expected])
    assert np.allclose(frozen[:, 0], numeric[:, 1])   # C2
    assert np.allclose(frozen[:, 1], numeric[:, 15])  # C16
    assert np.allclose(frozen[:, 2], numeric[:, 0])   # C1
    assert np.allclose(frozen[:, 5], numeric[:, 12])  # C13


def test_rho_is_aligned_with_scenario_ids():
    rho_df = pd.read_csv(PROCESSED_DIR / "risk_scenarios_tau99_neutral.csv")
    builder = QUBOBuilder(rho_df)

    assert np.isclose(builder.b.sum(), rho_df["rho"].sum())
    assert builder.b.shape == (16,)

    shuffled = rho_df.sample(frac=1.0, random_state=0)
    assert np.allclose(QUBOBuilder(shuffled).b, builder.b)

    one_hot = pd.DataFrame(
        {
            "risk_id": [scenario["id"] for scenario in RISK_SCENARIOS],
            "rho": np.zeros(len(RISK_SCENARIOS)),
        }
    )
    one_hot.loc[0, "rho"] = 1.0
    assert np.allclose(QUBOBuilder(one_hot).b, get_normalized_m()[0])


def main():
    test_frozen_prefix()
    test_columns_are_reordered_before_truncation()
    test_rho_is_aligned_with_scenario_ids()
    print("control-order checks passed")


if __name__ == "__main__":
    main()
