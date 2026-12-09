# fastapi-gke-service

Python web service, containerized and deployed on GKE.

`GET /hello?firstname=<first>&lastname=<last>` returns `{"message": "hello world <first> <last>"}`.

**Live:** http://34.158.152.218/hello?firstname=Foo&lastname=Bar

## Run

```bash
uv sync && uv run pytest                               # tests
docker build -f Containerfile -t fastapi-gke-service .  # image
kubectl apply -f k8s/                                  # deploy
```

## Notes

**Image**
- Two stages: uv installs the dependencies from `uv.lock` in a builder stage; the final image only gets the resulting `.venv` and the code. No uv, no test tools.
- `python:3.15.2-slim-trixie`, version pinned. Kept a shell to debug.
- Runs as non-root user `10001`. `CMD` in exec form, so uvicorn receives `SIGTERM` and stops cleanly.

**Runtime**
- FastAPI + uvicorn, one process per container: scaling is done with replicas.
- Host and port come from `UVICORN_HOST` / `UVICORN_PORT`, defaults set in the image, overridable at deploy time.
- Input validated by FastAPI: missing, empty, blank or over 100 characters returns `422`.

**Kubernetes**
- Deployment with 2 replicas (Spot nodes), readiness and liveness probes on `/health`.
- Minimal resources to run (`50m` CPU, `64Mi` requested, `128Mi` memory limit), not tuned under load.
- Security context: non-root, read-only filesystem, no privilege escalation, all capabilities dropped, seccomp `RuntimeDefault`.
- Service `LoadBalancer`: one HTTP service, no need for an Ingress or a Gateway.
- Image tagged with the git commit SHA, never `latest`.

**In CI, not in the image:** run the tests, build, scan, push tagged with the commit SHA, update the tag in the manifests.

**At runtime, not in the image:** anything that changes between environments (settings as env vars, replicas and resources in the manifests, secrets in a Kubernetes `Secret`). The same image runs everywhere.
