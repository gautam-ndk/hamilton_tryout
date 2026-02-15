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

- **dataflow.py** — Hamilton DAG nodes: `avg_3wk_spend(spend)`, `acquisition_cost(avg_3wk_spend, signups)`.
- **hamilton_demo.py** — Builds the driver from `dataflow`, runs with sample inputs, and prints the result.

To explore your own use case, add or change nodes in `dataflow.py` and pass your inputs via `execute(..., inputs=...)`.
