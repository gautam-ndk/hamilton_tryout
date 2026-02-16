# Hamilton tryout

Minimal [Hamilton](https://hamilton.dagworks.io/) demo: a small dataflow with pandas (marketing spend → rolling average → acquisition cost). No UI; run the script or the tests.

## Setup

- [uv](https://docs.astral.sh/uv/) (e.g. `curl -LsSf https://astral.sh/uv/install.sh | sh` or `pip install uv`).
- From the project root:

  ```bash
  uv sync
  ```

## Run the demo

```bash
uv run python hamilton_demo.py
```

Prints a DataFrame with `spend`, `signups`, `avg_3wk_spend`, and `acquisition_cost`.

## Run tests

```bash
uv run pytest tests/ -v
```

## Layout

**Marketing-spend demo (fixed DAG):**
- **dataflow.py** — Hamilton DAG nodes: `avg_3wk_spend(spend)`, `acquisition_cost(avg_3wk_spend, signups)`.
- **hamilton_demo.py** — Builds the driver from `dataflow`, runs with sample inputs, and prints the result.

**Flexible config-driven DAG:**
- **df_ops.py** — Primitives: `toggle_signs`, `rename_columns`, `filter_rows`, `concat_dfs` (all operate on pandas DataFrames).
- **flexible_dag.py** — Reads a JSON graph config (`nodes` with `op` + `inputs`, plus `output`), generates a Hamilton module at runtime, builds the driver, and runs it. Supports sequential pipelines and DAGs with fan-in (e.g. one node that takes two upstream nodes). Run: `uv run python flexible_dag.py`.

Config format: `{"nodes": {"name": {"op": "toggle_signs"|"rename_columns"|"filter_rows"|"concat_dfs", "inputs": ["raw_data", ...]}}, "output": "node_name", "rename_map": {...}, ...}`. To explore your own graph, change the JSON config and pass your DataFrame to `flexible_dag.run(config, raw_data)`.

**DAG images:** Running `uv run python flexible_dag.py` also generates DAG visualizations. Install the viz group so the Graphviz renderer is available in the venv: `uv sync --group viz`. On **Windows and Linux**, the `graphviz-static` package (in that group) bundles the `dot` binary, so PNGs are written with no system install. On **macOS**, `graphviz-static` does not ship a binary; the script writes `.dot` files (`dag_sequential.dot`, `dag_fan_in.dot`) which you can open in [edotor.net](https://edotor.net/) or convert to PNG after installing Graphviz (e.g. `brew install graphviz`).
