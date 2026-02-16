"""
Primitive DataFrame operations for the flexible DAG demo.
Used by dynamically generated Hamilton nodes; not used as Hamilton nodes directly.
"""

import pandas as pd


def toggle_signs(df: pd.DataFrame) -> pd.DataFrame:
    """Negate numeric columns; leave non-numeric unchanged."""
    result = df.copy()
    for col in result.columns:
        if pd.api.types.is_numeric_dtype(result[col]):
            result[col] = -result[col]
    return result


def rename_columns(df: pd.DataFrame, rename_map: dict) -> pd.DataFrame:
    """Rename columns per rename_map."""
    return df.rename(columns=rename_map)


def filter_rows(
    df: pd.DataFrame, filter_field: str, filter_value: object
) -> pd.DataFrame:
    """Keep rows where df[filter_field] == filter_value."""
    return df[df[filter_field] == filter_value].copy()


def concat_dfs(df_a: pd.DataFrame, df_b: pd.DataFrame) -> pd.DataFrame:
    """Concatenate two DataFrames vertically (axis=0)."""
    return pd.concat([df_a, df_b], axis=0, ignore_index=True)
