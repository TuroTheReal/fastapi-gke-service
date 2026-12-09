# fastapi-gke-service

<p align="center">
  <i>A small Python web service shipped end to end: production-grade container image, Kubernetes manifests, deployment on GKE.</i>
</p>

---

## 📌 About

`GET /hello?firstname=<first>&lastname=<last>` returns `hello world <first> <last>`.

**Live:** http://34.158.152.218/hello?firstname=Ada&lastname=Lovelace

| Component | Technology |
|-----------|------------|
| App | Python 3.15, FastAPI, uvicorn |
| Dependencies | uv (`pyproject.toml` + `uv.lock`) |
| Image | Multi-stage `Containerfile`, `python:3.15.2-slim-trixie` |
| Registry | Artifact Registry (`europe-west4`) |
| Runtime | GKE Standard, Deployment + Service `LoadBalancer` |

| Route | Behaviour |
|-------|-----------|
| `GET /hello` | `200` with `{"message": "hello world <first> <last>"}`. `422` if a name is missing, empty, blank or longer than 100 characters |
| `GET /health` | `200`, no external dependency. Used by the probes |

---

## 🏗️ Architecture

```
client ──:80──► Service LoadBalancer (Google L4 LB, public IP)
                     │ targetPort http (8080)
              ┌──────┴──────┐
              ▼             ▼
            Pod           Pod          Deployment, 2 replicas
         uvicorn:8080  uvicorn:8080    image tagged with the git commit SHA
```

---

## 📁 Project Structure

```
fastapi-gke-service/
├── app/main.py          # Routes and input validation
├── tests/test_main.py   # Route contract tests (status code, error location and type)
├── Containerfile        # Multi-stage build: uv builder, slim non-root runtime
├── .dockerignore        # Build context filter (Docker ignores .containerignore)
├── k8s/
│   ├── deployment.yaml
│   └── service.yaml
├── pyproject.toml
└── uv.lock
```

---

## 🚀 Quick Start

**Local** (requires [uv](https://docs.astral.sh/uv/)):

```bash
uv sync
uv run pytest
uv run uvicorn app.main:app --reload
```

**Image:**

```bash
docker build -f Containerfile -t fastapi-gke-service:dev .
docker run --rm -p 127.0.0.1:8080:8080 fastapi-gke-service:dev
```

**Deploy** (requires gcloud, kubectl, Docker; Cloud Shell has all three):

```bash
PROJECT=arthurbernard-d-wiremind-819c
IMAGE=europe-west4-docker.pkg.dev/$PROJECT/hiring-test/fastapi-gke-service:$(git rev-parse --short HEAD)

gcloud container clusters get-credentials hiring-test --zone europe-west4-a --project $PROJECT
gcloud auth configure-docker europe-west4-docker.pkg.dev

docker build -f Containerfile -t $IMAGE . && docker push $IMAGE
# set the same tag in k8s/deployment.yaml, then:
kubectl apply -f k8s/
kubectl get svc fastapi-gke-service   # EXTERNAL-IP
```

---

## 📝 Design Notes

### Image

- **Multi-stage.** The builder installs dependencies with uv from `uv.lock` (`--locked`, so a lockfile out of sync with `pyproject.toml` fails the build; `--no-dev`, so no test tooling ships). The runtime stage only receives the resulting `.venv` and the `app/` source: uv is not in the final image.
- **Base `python:3.15.2-slim-trixie`**, pinned to the patch and Debian release. Slim over Alpine (glibc, prebuilt wheels work as is). Kept a shell on purpose for live debugging; distroless is the next step once that is no longer needed.
- **Non-root:** numeric `USER 10001:10001`, so Kubernetes can verify `runAsNonRoot`. Application files stay owned by root, read-only for the process.
- **Exec-form `CMD`:** uvicorn is PID 1 and receives `SIGTERM` directly, so rolling updates shut down gracefully.
- **Layer order:** lockfile and dependency install come before the source, so a code change rebuilds one small layer only.
- No `HEALTHCHECK`: Kubernetes ignores it and uses its own probes.

### Runtime

- **One uvicorn worker per container.** Scaling is done with replicas, so Kubernetes sees, probes and restarts every process.
- **Port 8080**, above 1024, so no Linux capability is needed. Overridable with `UVICORN_PORT` without rebuilding.
- Logs go to stdout, unbuffered (`PYTHONUNBUFFERED=1`).

### Kubernetes

- **Deployment, 2 replicas** on Spot nodes.
- **Resources:** requests `50m` CPU / `64Mi`, memory limit `128Mi`. No CPU limit, which would only add throttling.
- **Probes:** readiness and liveness both on `/health`. The app has no dependency, so ready and alive mean the same thing. Readiness runs every 5 s; liveness has a 2 s timeout and needs 3 consecutive failures.
- **Security context:** `runAsNonRoot`, UID/GID 10001, `seccompProfile: RuntimeDefault`, no privilege escalation, read-only root filesystem, all capabilities dropped. The image states who it runs as; the platform enforces what it may do.
- **Service `LoadBalancer`:** a single HTTP service, so a layer 4 load balancer is enough. No Ingress or Gateway.
- **Image referenced by commit SHA**, never `latest`: what runs is traceable to a commit, and rollback means redeploying the previous SHA.

### In CI or at runtime, not in the image

| Where | What |
|-------|------|
| CI | Run `pytest`; build; scan the image (Artifact Analysis or Trivy); push tagged with the commit SHA; authenticate to GCP with Workload Identity Federation (no stored key); update the image tag in the manifests (or let Argo CD sync them) |
| Runtime | Configuration through environment variables (`UVICORN_PORT`), replicas, resources and security context in the manifests, secrets in Kubernetes `Secret` or Secret Manager. The same image runs in every environment |

---

## ⚠️ Constraints & Limitations

| Current | Next step |
|---------|-----------|
| Both pods can land on the same Spot node | `topologySpreadConstraints` + `PodDisruptionBudget` |
| LB IP is ephemeral (tied to the Service) | Reserve a static IP |
| Plain HTTP on a raw IP | Gateway API with a managed certificate and a domain |
| `default` namespace | Dedicated namespace |
| Base image pinned by tag | Pin by digest |
| Manual build and deploy | CI pipeline above |
