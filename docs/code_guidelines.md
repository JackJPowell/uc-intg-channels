# Code guidelines

Use 120 character lines and double quotes. Tool configuration lives in `pyproject.toml`;
Ruff replaces the former separate lint, format, and import sorting tools.

Install Python 3.14 dependencies:

```sh
uv sync
```

Run the same checks used by the shared build workflow:

```sh
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

Apply import sorting and formatting:

```sh
uv run ruff check --fix .
uv run ruff format .
```

ty checks `intg-channels` and `tests` against the supported Python 3.11 minimum,
using the installed dependencies for import resolution. The integration directory
is an extra import path for both ty and pytest. ty checks function bodies using
inferred and declared types; it does not enforce mypy's former requirement for
explicit function annotations. Keep new code annotated.

The shared build workflow selects ty automatically from the typing dependency
group and configuration. See [device lifecycle](device_lifecycle.md) for the
framework contract and intentional polling behavior.
