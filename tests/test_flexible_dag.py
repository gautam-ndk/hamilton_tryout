"""TDD tests for flexible config-driven DAG (df_ops primitives + graph execution)."""

import pandas as pd
import pytest

# Primitives
import df_ops

# Graph runner (build_driver_from_config, run)
import flexible_dag


# ----- Sample data -----

@pytest.fixture
def sample_df():
    """Small DataFrame for tests: id, amount (numeric)."""
    return pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [10, -20, 30],
    })


@pytest.fixture
def sample_df_with_str():
    """DataFrame with string column for filter tests."""
    return pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [10, -20, 30],
        "label": ["a", "b", "a"],
    })


# ----- df_ops unit tests -----

def test_toggle_signs_negates_numeric_columns(sample_df):
    """toggle_signs negates numeric columns only."""
    result = df_ops.toggle_signs(sample_df)
    assert list(result["amount"]) == [-10, 20, -30]
    assert list(result["id"]) == [-1, -2, -3]


def test_toggle_signs_leaves_non_numeric_unchanged(sample_df_with_str):
    """toggle_signs does not change object/string columns."""
    result = df_ops.toggle_signs(sample_df_with_str)
    assert list(result["label"]) == ["a", "b", "a"]
    assert list(result["amount"]) == [-10, 20, -30]


def test_rename_columns_renames_per_dict(sample_df):
    """rename_columns renames columns per rename_map."""
    result = df_ops.rename_columns(sample_df, {"amount": "value", "id": "key"})
    assert "value" in result.columns and "amount" not in result.columns
    assert "key" in result.columns and "id" not in result.columns
    assert len(result) == 3


def test_filter_rows_keeps_matching_rows(sample_df_with_str):
    """filter_rows keeps rows where df[filter_field] == filter_value."""
    result = df_ops.filter_rows(sample_df_with_str, "label", "a")
    assert len(result) == 2
    assert list(result["label"]) == ["a", "a"]
    assert list(result["id"]) == [1, 3]


def test_filter_rows_by_numeric(sample_df):
    """filter_rows works with numeric filter_value."""
    result = df_ops.filter_rows(sample_df, "id", 2)
    assert len(result) == 1
    assert result.iloc[0]["id"] == 2
    assert result.iloc[0]["amount"] == -20


def test_concat_dfs_concatenates_vertically(sample_df):
    """concat_dfs returns pd.concat([df_a, df_b], axis=0)."""
    df_a = sample_df.iloc[:1]
    df_b = sample_df.iloc[1:2]
    result = df_ops.concat_dfs(df_a, df_b)
    assert len(result) == 2
    pd.testing.assert_frame_equal(result.reset_index(drop=True), sample_df.iloc[:2].reset_index(drop=True))


# ----- Flexible DAG integration tests -----

def test_sequential_config_toggled_then_renamed(sample_df):
    """Graph: raw_data -> toggled -> result (rename). Result has toggled values and new column names."""
    config = {
        "nodes": {
            "toggled": {"op": "toggle_signs", "inputs": ["raw_data"]},
            "result": {"op": "rename_columns", "inputs": ["toggled", "rename_map"]},
        },
        "output": "result",
        "rename_map": {"amount": "value", "id": "key"},
    }
    result_df = flexible_dag.run(config, sample_df)
    assert "value" in result_df.columns and "key" in result_df.columns
    assert list(result_df["value"]) == [-10, 20, -30]
    assert len(result_df) == 3


def test_fan_in_config_combined_has_two_predecessors(sample_df):
    """Graph: raw_data -> toggled, raw_data -> renamed, combined(toggled, renamed). Result is concat of two branches."""
    config = {
        "nodes": {
            "toggled": {"op": "toggle_signs", "inputs": ["raw_data"]},
            "renamed": {"op": "rename_columns", "inputs": ["raw_data", "rename_map"]},
            "combined": {"op": "concat_dfs", "inputs": ["toggled", "renamed"]},
        },
        "output": "combined",
        "rename_map": {"amount": "value"},
    }
    result_df = flexible_dag.run(config, sample_df)
    # toggled has 3 rows (amount negated), renamed has 3 rows (amount col -> value). Concat = 6 rows.
    assert len(result_df) == 6
    # Should have mixed columns: toggled has id, amount; renamed has id, value. Concat may have both or align.
    assert result_df is not None and isinstance(result_df, pd.DataFrame)


def test_run_returns_dataframe(sample_df):
    """run(config, raw_data) returns a pandas DataFrame."""
    config = {
        "nodes": {"result": {"op": "toggle_signs", "inputs": ["raw_data"]}},
        "output": "result",
    }
    result = flexible_dag.run(config, sample_df)
    assert isinstance(result, pd.DataFrame)
