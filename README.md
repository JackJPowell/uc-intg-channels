# Unfolded Circle Channels Integration

Control the [Channels app](https://getchannels.com/) from your [Unfolded Circle Remote Two/3](https://www.unfoldedcircle.com/). Supports live TV, DVR playback, and more via the Channels HTTP API.

Built with the [ucapi-framework](https://github.com/jackjpowell/ucapi-framework).

## Features

- **Automatic discovery** via mDNS (`_channels_app._tcp`) with manual IP fallback
- **Media player entity** with full playback control:
  - Play/Pause, Stop
  - Channel Up/Down, Previous Channel
  - Skip Forward/Backward (chapter marks)
  - Seek Forward/Backward
  - Mute Toggle
  - Now playing metadata: title, episode, artwork, position, duration
- **Simple commands**: Toggle Closed Captions, Toggle Record, Seek Forward, Seek Backward
- Polls the Channels app every 10 seconds (configurable)

## Requirements

- [Channels app](https://getchannels.com/) running on Apple TV, NVIDIA SHIELD, or other supported device
- Channels app must be reachable on port `57000` from the Remote

## Project Structure

```
├── driver.json              # Integration metadata and configuration
├── intg-channels/
│   ├── const.py             # Constants and device configuration dataclass
│   ├── device.py            # Device communication and state management
│   ├── discover.py          # mDNS device discovery
│   ├── driver.py            # Main entry point
│   ├── media_player.py      # Media player entity
│   └── setup.py             # Setup flow and user configuration
├── Dockerfile               # Container build configuration
├── pyproject.toml           # Dependencies and tool configuration
└── uv.lock                  # Committed dependency baseline
```

## Development

### Prerequisites

- Python 3.14 for builds and development (application minimum: 3.11)
- [uv](https://docs.astral.sh/uv/)

### Local Development

1. Install dependencies:
   ```bash
   uv sync
   ```

2. Run the integration:
   ```bash
   uv run python intg-channels/driver.py
   ```

Dependencies live in `pyproject.toml`; commit it together with `uv.lock` after changes.
Use `uv add LIBRARY` or `uv add --dev TOOL`, and `uv lock --upgrade-package PACKAGE`
for a deliberate upgrade. Local commands and Docker builds update stale lockfiles
automatically. The shared release workflow requires the committed lockfile to be current.
The `test`, `lint`, `typing`, and `build` groups match the demo; `dev` includes them all.

Run the checks with `uv run ruff check .`, `uv run ruff format --check .`,
`uv run ty check`, and `uv run pytest`. See [code guidelines](docs/code_guidelines.md).
Run `bash setup.sh` once per clone to enable tag version checks in the pre-push hook.

### Releases

The [build workflow](.github/workflows/build.yml) calls
[uc-intg-build@v1](https://github.com/JackJPowell/uc-intg-build/tree/v1), matching
[uc-intg-demo](https://github.com/JackJPowell/uc-intg-demo/blob/main/.github/workflows/build.yml).
Keep `driver.json` and `pyproject.toml` versions equal, run `uv lock`, and add release notes
to `CHANGELOG.md` before committing and pushing a `vVERSION` tag. Tag pushes publish releases; manual
workflow runs build and validate without publishing because this caller does not
supply the shared workflow's explicit `release-tag` opt-in.

The shared workflow runs checks, builds a native ARM64 PyInstaller distribution,
validates its archive and required glibc symbols against 2.38, builds Docker images
for amd64 and arm64, and publishes the release after successful builds. Its archive
name and standard SHA-256 checksum format are owned by the shared workflow. Extraction
still produces `driver.json` and `bin/driver` with its `_internal` directory.
The shared workflow derives the Docker image name from the repository, preserving
`ghcr.io/jackjpowell/uc-intg-channels` with version and `latest` tags for stable releases.

The current shared workflow uses Ubuntu 24.04 ARM hosts, requires an up-to-date lockfile,
and builds Docker after packaging. These differ from the older migration specification's
Ubuntu 22.04 baseline, automatic CI lock updates, and concurrent jobs. Its ELF check
must pass; device testing on glibc 2.38 is still required before accepting a release.

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `UC_LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | `DEBUG` |
| `UC_CONFIG_HOME` | Configuration directory path | `/config` |
| `UC_INTEGRATION_INTERFACE` | Network interface to bind | `0.0.0.0` |
| `UC_INTEGRATION_HTTP_PORT` | HTTP port for the integration | `9090` |
| `UC_DISABLE_MDNS_PUBLISH` | Disable mDNS advertisement | `false` |
| `UC_CHANNELS_POLL_INTERVAL` | Polling interval in seconds | `10` |

## Deployment

### Install on Remote

1. Build the integration package (tar.gz file)
2. Upload via the Remote's web configurator under Integrations
3. The integration will scan for Channels app instances on your network automatically, or prompt you to enter the IP address manually

### Docker

```bash
docker run -d \
  --name=uc-intg-channels \
  --network host \
  -v $(pwd)/config:/config \
  --restart unless-stopped \
  ghcr.io/jackjpowell/uc-intg-channels:latest
```

Both existing Dockerfiles use Python 3.14 and install dependencies into `/opt/venv`
at build time. Production installs runtime dependencies only; `dev/Dockerfile` also
installs the development groups and retains nodemon. Build the development image with
`docker build -f dev/Dockerfile -t uc-intg-channels:dev .`.

Startup uses `/opt/venv/bin/python` explicitly. Existing deployments may need to remove
a persisted custom command or change it to `/opt/venv/bin/python -u intg-channels/driver.py`.
Preserve the `/config` volume when recreating containers. Update `.python-version`
and both Docker base images together when changing Python versions.

### Docker Compose

```yaml
services:
  uc-intg-channels:
    image: ghcr.io/jackjpowell/uc-intg-channels:latest
    container_name: uc-intg-channels
    network_mode: host
    volumes:
      - ./config:/config
    restart: unless-stopped
```

## Resources

- [Channels App](https://getchannels.com/)
- [UCAPI Framework](https://github.com/jackjpowell/ucapi-framework)
- [UC Integration Python Library](https://github.com/aitatoi/integration-python-library)
- [Unfolded Circle Developer Documentation](https://github.com/unfoldedcircle/core-api)

## License

Mozilla Public License Version 2.0 - see [LICENSE](LICENSE) for details.
