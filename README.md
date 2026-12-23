# frty2 Local Service

A small HTTP service that demonstrates a predictable FastAPI deployment with Docker Compose, a non-root container user, a lightweight health endpoint, and automated tests.

## Architecture

```text
Client / Docker health check -> Compose port mapping -> Uvicorn -> FastAPI
```

The app exposes `GET /` for service metadata and `GET /health` for a lightweight liveness response. It has no database or external service dependencies.

## Technology stack

- Python 3.13
- FastAPI 0.115.12
- Uvicorn 0.34.2
- Docker and Docker Compose
- Pytest 8.3.5 and FastAPI TestClient (HTTPX 0.28.1)

Runtime dependencies are in `requirements.txt`; `requirements-dev.txt` adds test dependencies. Versions are pinned for repeatable installs.

## Prerequisites

- Docker Engine with the `docker compose` plugin
- `curl` for manual HTTP checks
- Python 3.13 and pip for running tests outside Docker

## Build and start

From the project directory:

```sh
docker compose up -d --build
```

Compose builds the image and starts the service in the background on port 8000. Uvicorn is the container's main process (PID 1) because the Dockerfile uses an exec-form `CMD` and Compose does not insert an init process. The container runs as UID 10001, has a 128 MiB memory limit, and has a 0.5 CPU limit.

## Stop

```sh
docker compose down
```

## Verify the service

```sh
curl -i http://localhost:8000/
curl -i http://localhost:8000/health
docker compose ps
docker inspect --format '{{.State.Health.Status}}' "$(docker compose ps -q app)"
docker exec "$(docker compose ps -q app)" cat /proc/1/comm
docker exec "$(docker compose ps -q app)" cat /proc/1/cmdline
docker compose logs app
```

The root response includes the application name, version, and service status. The health response is HTTP 200 with `{"status":"healthy"}`.

## Run automated tests

Install development dependencies in a virtual environment, then run pytest:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The TestClient tests exercise the ASGI application directly without starting a server or requiring Docker.

## Health check and restart behavior

Compose runs the container health check every 30 seconds. It makes a local request to `/health`, with a 3 second timeout and up to 3 retries after a 5 second startup grace period. Docker records the result as `starting`, `healthy`, or `unhealthy` and exposes it through `docker compose ps` and `docker inspect`.

The health check reports status; it does not itself restart an unhealthy container. `restart: unless-stopped` asks Docker to restart the container when its main process exits unexpectedly, and also restarts it after a Docker daemon restart unless an operator stopped it. A process that stays alive while returning failing health checks is not automatically restarted by this policy. Since Uvicorn is PID 1, an unexpected Uvicorn exit ends the container and allows this restart policy to act.

To demonstrate automatic process recovery, first record the ID and restart count, then kill the container's main process:

```sh
container_id="$(docker compose ps -q app)"
docker inspect --format 'ID={{.Id}} RestartCount={{.RestartCount}}' "$container_id"
docker kill "$container_id"
```

Wait for Docker to restart it, without running `docker compose up` in between. Then inspect the same ID and an increased restart count, check health, and make an HTTP request:

```sh
docker inspect --format 'ID={{.Id}} RestartCount={{.RestartCount}} Health={{.State.Health.Status}}' "$container_id"
curl -i http://localhost:8000/health
```

Recovery is verified only when the restart count has increased and the service responds again. A `docker kill` test terminates the container's main process and is intended for this recovery demonstration.

## Troubleshooting

- **Port 8000 is busy:** stop the process using that port, then run Compose again.
- **Container is unhealthy:** check `docker compose logs app`, then query `curl -i http://localhost:8000/health`.
- **Image build fails while pulling the base image:** check Docker daemon access and network connectivity, then retry `docker compose up -d --build`.
- **Docker permission denied:** confirm the daemon is running and that your account can access it; reconnect your shell after any group membership change.
- **Tests cannot import dependencies:** activate the project virtual environment and install `requirements-dev.txt`.

## Known limitations

- The health endpoint checks that the HTTP process responds; there are no downstream dependencies to check.
- The app has no authentication, persistence, metrics, or structured request logging because it serves only a basic demo.
- Dependency pins provide repeatable versions but do not include hashes or an automated vulnerability update process.

## What I would improve with more time

I would add CI that runs the tests and builds the image on each change, then add a small integration check against a running container. This would catch packaging and deployment issues in addition to application-level regressions.
