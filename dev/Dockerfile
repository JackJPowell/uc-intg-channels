# Development Dockerfile with nodemon for auto-reload
FROM python:3.14-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Install nodemon for auto-reload on file changes
RUN apt-get update && apt-get install -y npm && npm install -g nodemon

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --no-install-project
RUN /opt/venv/bin/python -c "import ucapi, ucapi_framework, aiohttp, pyee, zeroconf"

COPY . .

CMD ["/opt/venv/bin/python", "-u", "intg-channels/driver.py"]
