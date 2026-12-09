# fastapi-gke-service

Python web service, containerized and deployed on GKE.

`GET /hello?firstname=<first>&lastname=<last>` returns `{"message": "hello world <first> <last>"}`.

**Live:** http://34.158.152.218/hello?firstname=Foo&lastname=Bar

## Run

```bash
uv sync && uv run pytest                     # tests
uv run uvicorn app.main:app --reload         # run locally on :8000

IMAGE=europe-west4-docker.pkg.dev/arthurbernard-d-wiremind-819c/hiring-test/fastapi-gke-service:$(git rev-parse --short HEAD)
docker build -f Containerfile -t $IMAGE . && docker push $IMAGE
# set this tag in k8s/deployment.yaml, then:
kubectl apply -f k8s/ && kubectl rollout status deployment/fastapi-gke-service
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

**In CI, not in the image:** run the tests, build, scan, push tagged with the commit SHA, update the tag in the manifests, then deploy (`kubectl apply`, or Argo CD syncing the manifests).

**At runtime, not in the image:** what differs between dev and prod (port, number of pods, memory, passwords) lives in the manifests and in Kubernetes Secrets, not in the image. The image is built once, and that same image runs in dev and in prod.
