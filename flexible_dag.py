"""
Config-driven flexible DAG: build a Hamilton driver from a JSON graph config.
Graph has nodes (op + inputs); a node can depend on multiple nodes (fan-in).
"""

import pathlib
import sys
import types

import pandas as pd

from hamilton import driver, registry

import df_ops

registry.disable_autoload()

VALID_OPS = {"toggle_signs", "rename_columns", "filter_rows", "concat_dfs"}
EXTERNAL_INPUTS = {"raw_data", "rename_map", "filter_field", "filter_value"}


def _validate_config(config: dict) -> None:
    """Raise if config has unknown ops or invalid input references."""
    nodes = config.get("nodes") or {}
    node_names = set(nodes.keys())
    for name, spec in nodes.items():
        op = spec.get("op")
        if op not in VALID_OPS:
            raise ValueError(f"Unknown op '{op}' for node '{name}'")
        for inp in spec.get("inputs") or []:
            if inp not in node_names and inp not in EXTERNAL_INPUTS:
                raise ValueError(f"Unknown input '{inp}' for node '{name}'")
    if config.get("output") and config["output"] not in node_names:
        raise ValueError(f"Output node '{config['output']}' not in nodes")


def _op_call_args(op: str, param_names: list[str]) -> str:
    """Return the argument list string for df_ops.<op>(...)."""
    if op == "toggle_signs":
        return param_names[0]
    if op == "rename_columns":
        return f"{param_names[0]}, rename_map"
    if op == "filter_rows":
        return f"{param_names[0]}, filter_field, filter_value"
    if op == "concat_dfs":
        return f"{param_names[0]}, {param_names[1]}"
    raise ValueError(f"Unknown op: {op}")


def _param_annotation(inp: str, node_names: set[str]) -> str:
    """Type hint string for a parameter (node -> DataFrame, external -> appropriate type)."""
    if inp in node_names:
        return "pd.DataFrame"
    if inp == "raw_data":
        return "pd.DataFrame"
    if inp == "rename_map":
        return "dict"
    if inp == "filter_field":
        return "str"
    if inp == "filter_value":
        return "object"
    return "object"


def _build_graph_module(config: dict) -> types.ModuleType:
    """Generate a Python module with one function per node; params = inputs (for Hamilton wiring).

    Hamilton builds its DAG by discovering functions in modules passed to Builder.with_modules().
    There is no official API to add nodes programmatically from a config (e.g. JSON) without
    having real Python callables. So we generate a module from the config and pass it to the driver.
    See: https://hamilton.dagworks.io/en/latest/concepts/node/ (functions = nodes),
    https://hamilton.dagworks.io/en/latest/concepts/builder/ (with_modules).
    """
    _validate_config(config)
    nodes = config["nodes"]
    node_names = set(nodes.keys())

    lines = [
        "import pandas as pd",
        "import df_ops",
        "",
    ]
    for name, spec in nodes.items():
        op = spec["op"]
        inputs = spec.get("inputs") or []
        params = [f"{p}: {_param_annotation(p, node_names)}" for p in inputs]
        params_str = ", ".join(params)
        call_args = _op_call_args(op, inputs)
        lines.append(f"def {name}({params_str}) -> pd.DataFrame:")
        lines.append(f"    return df_ops.{op}({call_args})")
        lines.append("")

    source = "\n".join(lines)
    mod_name = "_generated_graph"
    mod = types.ModuleType(mod_name)
    mod.__file__ = "<generated>"
    mod.__name__ = mod_name
    exec_globals = {"pd": pd, "df_ops": df_ops}
    exec(source, exec_globals)
    for name in node_names:
        if name in exec_globals:
            fn = exec_globals[name]
            fn.__module__ = mod_name
            setattr(mod, name, fn)
    sys.modules[mod_name] = mod
    return mod


def build_driver_from_config(config: dict):
    """Build a Hamilton driver from a graph config (nodes + output)."""
    graph_module = _build_graph_module(config)
    return (
        driver.Builder()
        .with_config({})
        .with_modules(graph_module)
        .build()
    )


def write_dag_png(config: dict, output_path: str) -> None:
    """
    Build the driver for the config and write a PNG of the full DAG to output_path.
    Uses graphviz-static (bundled in the venv) on Windows/Linux; on macOS the dot
    binary is not in the venv so we write a .dot file and suggest installing graphviz.
    """
    try:
        from graphviz_static import load_paths
        load_paths()
    except ImportError:
        pass
    dr = build_driver_from_config(config)
    dot = dr.display_all_functions(
        output_file_path=None,
        render_kwargs={"view": False},
    )
    if dot is None:
        return
    base, ext = output_path.rsplit(".", 1) if "." in output_path else (output_path, "png")
    try:
        pathlib.Path(base + ".png").write_bytes(dot.pipe(format="png"))
    except Exception as e:
        try:
            from graphviz.backend import execute
            is_missing_dot = isinstance(e, execute.ExecutableNotFound)
        except ImportError:
            is_missing_dot = "dot" in str(e).lower()
        if is_missing_dot:
            dot_path = base + ".dot"
            pathlib.Path(dot_path).write_text(dot.source, encoding="utf-8")
            raise RuntimeError(
                f"Graphviz 'dot' not found in PATH. PNG not written. "
                f"DOT source saved to {dot_path}. "
                "On macOS install with: brew install graphviz. "
                "On Windows/Linux, uv sync --group viz should provide it via graphviz-static."
            ) from e
        raise


def run(config: dict, raw_data: pd.DataFrame) -> pd.DataFrame:
    """
    Run the graph defined by config with raw_data as input.
    Returns the DataFrame produced by the node named in config["output"].
    """
    dr = build_driver_from_config(config)
    output_node = config["output"]
    inputs = {"raw_data": raw_data}
    if "rename_map" in config:
        inputs["rename_map"] = config["rename_map"]
    if "filter_field" in config:
        inputs["filter_field"] = config["filter_field"]
    if "filter_value" in config:
        inputs["filter_value"] = config["filter_value"]

    result = dr.execute([output_node], inputs=inputs)
    return result[output_node]


if __name__ == "__main__":
    sample = pd.DataFrame({"id": [1, 2, 3], "amount": [10, -20, 30]})

    configs = [
        {
            "name": "Sequential (toggle -> rename)",
            "config": {
                "nodes": {
                    "toggled": {"op": "toggle_signs", "inputs": ["raw_data"]},
                    "result": {"op": "rename_columns", "inputs": ["toggled", "rename_map"]},
                },
                "output": "result",
                "rename_map": {"amount": "value", "id": "key"},
            },
        },
        {
            "name": "Fan-in (two branches -> concat)",
            "config": {
                "nodes": {
                    "toggled": {"op": "toggle_signs", "inputs": ["raw_data"]},
                    "renamed": {"op": "rename_columns", "inputs": ["raw_data", "rename_map"]},
                    "combined": {"op": "concat_dfs", "inputs": ["toggled", "renamed"]},
                },
                "output": "combined",
                "rename_map": {"amount": "value"},
            },
        },
    ]

    for item in configs:
        print(f"\n--- {item['name']} ---")
        df = run(item["config"], sample)
        print(df)

    # Generate DAG PNGs for both configs (venv: uv sync --group viz; on macOS, brew install graphviz for PNG)
    print("\n--- Generating DAG PNGs ---")
    for i, label in [(0, "dag_sequential.png"), (1, "dag_fan_in.png")]:
        try:
            write_dag_png(configs[i]["config"], label)
            print(f"Wrote {label}")
        except ImportError as e:
            print(f"Skip {label} (missing graphviz): {e}")
        except RuntimeError as e:
            print(e)
    sys.exit(0)
