"""TDD tests for the Hamilton marketing-spend dataflow."""

import pandas as pd
import pytest

# Module under test will provide driver builder and functions
import hamilton_demo


@pytest.fixture
def sample_inputs():
    """Same inputs as the official Hamilton example (6 weeks)."""
    index = pd.date_range("2022-01-01", periods=6, freq="W")
    return {
        "signups": pd.Series([1, 10, 50, 100, 200, 400], index=index),
        "spend": pd.Series([10, 10, 20, 40, 40, 50], index=index),
    }


@pytest.fixture
def output_columns():
    """Columns we request from the dataflow."""
    return [
        "spend",
        "signups",
        "avg_3wk_spend",
        "acquisition_cost",
    ]


def test_driver_returns_dataframe(sample_inputs, output_columns):
    """Execute returns a pandas DataFrame."""
    dr = hamilton_demo.build_driver()
    result = dr.execute(output_columns, inputs=sample_inputs)
    assert isinstance(result, pd.DataFrame)


def test_result_has_required_columns(sample_inputs, output_columns):
    """Result contains spend, signups, avg_3wk_spend, acquisition_cost."""
    dr = hamilton_demo.build_driver()
    result = dr.execute(output_columns, inputs=sample_inputs)
    for col in output_columns:
        assert col in result.columns, f"Missing column: {col}"


def test_result_has_same_index_as_inputs(sample_inputs, output_columns):
    """Result index matches input series index."""
    dr = hamilton_demo.build_driver()
    result = dr.execute(output_columns, inputs=sample_inputs)
    expected_index = sample_inputs["spend"].index
    pd.testing.assert_index_equal(result.index, expected_index)


def test_avg_3wk_spend_is_rolling_mean_of_spend(sample_inputs, output_columns):
    """avg_3wk_spend is spend.rolling(3).mean()."""
    dr = hamilton_demo.build_driver()
    result = dr.execute(output_columns, inputs=sample_inputs)
    spend = sample_inputs["spend"]
    expected_avg = spend.rolling(3).mean()
    pd.testing.assert_series_equal(
        result["avg_3wk_spend"],
        expected_avg,
        check_names=False,
    )


def test_acquisition_cost_is_avg_3wk_spend_over_signups(sample_inputs, output_columns):
    """acquisition_cost equals avg_3wk_spend / signups."""
    dr = hamilton_demo.build_driver()
    result = dr.execute(output_columns, inputs=sample_inputs)
    expected_acq = result["avg_3wk_spend"] / result["signups"]
    pd.testing.assert_series_equal(
        result["acquisition_cost"],
        expected_acq,
        check_names=False,
    )


def test_acquisition_cost_expected_values(sample_inputs, output_columns):
    """Spot-check acquisition_cost = avg_3wk_spend / signups."""
    dr = hamilton_demo.build_driver()
    result = dr.execute(output_columns, inputs=sample_inputs)
    # Rows 2–5: avg_3wk_spend is (10+10+20)/3, (10+20+40)/3, (20+40+40)/3, (40+40+50)/3
    assert result.loc[result.index[2], "acquisition_cost"] == pytest.approx(13.333333 / 50)
    assert result.loc[result.index[3], "acquisition_cost"] == pytest.approx(23.333333 / 100)
    assert result.loc[result.index[4], "acquisition_cost"] == pytest.approx(33.333333 / 200)
    assert result.loc[result.index[5], "acquisition_cost"] == pytest.approx(43.333333 / 400)
