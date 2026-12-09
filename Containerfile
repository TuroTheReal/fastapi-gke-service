FROM python:3.15.2-slim-trixie AS builder

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_PYTHON_DOWNLOADS=never

WORKDIR /code

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev


FROM python:3.15.2-slim-trixie AS runtime

ENV PATH="/code/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV UVICORN_PORT=8080
ENV UVICORN_HOST=0.0.0.0

WORKDIR /code

COPY --from=builder /code/.venv /code/.venv
COPY app/ ./app/

USER 10001:10001
EXPOSE 8080

CMD ["uvicorn", "app.main:app"]