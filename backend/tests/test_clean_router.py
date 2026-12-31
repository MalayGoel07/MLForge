import importlib
import sys
import types

import pandas as pd
import pytest


@pytest.fixture
def cleaner(monkeypatch):
    # Importing the app security module initializes MongoDB. The cleaning
    # pipeline tests do not need authentication or a database connection.
    security_stub = types.ModuleType("backend.security")
    security_stub.get_current_active_user = lambda: None
    monkeypatch.setitem(sys.modules, "backend.security", security_stub)
    sys.modules.pop("backend.ml.clean_router", None)
    module = importlib.import_module("backend.ml.clean_router")
    yield module
    sys.modules.pop("backend.ml.clean_router", None)


def sample_frame():
    return pd.DataFrame(
        {
            "value": [1.0, 2.0, 100.0, None],
            "label": ["a", "a", "b", "b"],
        }
    )


def test_training_safe_cleaning_defers_fitted_transforms(cleaner):
    frame = sample_frame()
    config = {
        "target_column": "label",
        "excluded_columns": ["label"],
        "impute_numeric": {"enabled": True, "strategy": "median"},
        "skew": {"enabled": True, "method": "log", "threshold": 0},
        "outliers": {"enabled": True, "method": "iqr_clip", "factor": 1.5},
    }

    cleaned, log = cleaner.apply_pipeline(frame, config)

    pd.testing.assert_series_equal(cleaned["value"], frame["value"], check_names=False)
    pd.testing.assert_series_equal(cleaned["label"], frame["label"], check_names=False)
    assert any("Deferred numeric imputation" in entry for entry in log)
    assert any("Skipped skew transforms" in entry for entry in log)
    assert any("Skipped outlier handling" in entry for entry in log)


def test_exploratory_cleaning_still_applies_requested_transforms(cleaner):
    frame = sample_frame()
    config = {
        "impute_numeric": {"enabled": True, "strategy": "median"},
        "skew": {"enabled": True, "method": "log", "threshold": 0},
    }

    cleaned, log = cleaner.apply_pipeline(frame, config)

    assert cleaned["value"].notna().all()
    assert not cleaned["value"].equals(frame["value"].fillna(frame["value"].median()))
    assert any("Filled missing values" in entry for entry in log)
    assert any("Applied log" in entry for entry in log)
