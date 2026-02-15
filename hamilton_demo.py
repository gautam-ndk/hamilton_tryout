"""
Hamilton demo: marketing-spend dataflow.
Inputs: spend, signups. Derived: avg_3wk_spend, acquisition_cost.
Run: uv run python hamilton_demo.py
"""

import sys

import pandas as pd

from hamilton import base, driver, registry

import dataflow

# Reduce startup time when many extensions are installed
registry.disable_autoload()


def build_driver():
    """Build and return a Hamilton driver for the dataflow module."""
    return (
        driver.Builder()
        .with_config({})
        .with_modules(dataflow)
        .with_adapters(base.PandasDataFrameResult())
        .build()
    )


if __name__ == "__main__":
    index = pd.date_range("2022-01-01", periods=6, freq="W")
    initial_columns = {
        "signups": pd.Series([1, 10, 50, 100, 200, 400], index=index),
        "spend": pd.Series([10, 10, 20, 40, 40, 50], index=index),
    }
    output_columns = [
        "spend",
        "signups",
        "avg_3wk_spend",
        "acquisition_cost",
    ]
    dr = build_driver()
    df = dr.execute(output_columns, inputs=initial_columns)
    print(df)
    sys.exit(0)
