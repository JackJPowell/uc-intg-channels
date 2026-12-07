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
uv run mypy
uv run pytest
```

Apply import sorting and formatting:

```sh
uv run ruff check --fix .
uv run ruff format .
```

Mypy checks `intg-channels` against the supported Python 3.11 minimum, including
untyped function bodies and annotated UC library source. Pytest discovers `tests`
and adds `intg-channels` to the import path.
