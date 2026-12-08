FROM python:3.14-alpine3.23@sha256:7c68a82e9ba8544ff4552abaa5b03907d1d9f9f6925eb2b229c0dff842078838 AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev

COPY . /app

FROM python:3.14-alpine3.23@sha256:7c68a82e9ba8544ff4552abaa5b03907d1d9f9f6925eb2b229c0dff842078838 AS runtime

RUN addgroup -S appgroup && adduser -S -G appgroup -h /home/appuser appuser

WORKDIR /app

COPY --from=build --chown=appuser:appgroup /app/.venv /app/.venv

COPY --from=build --chown=appuser:appgroup /app/app /app/app

COPY --from=build --chown=appuser:appgroup /app/assets /app/assets

COPY --from=build --chown=appuser:appgroup /app/main.py /app/streamlit_app.py /app/login_mediflow.py /app/inicio_mediflow.py /app/

ENV PATH="/app/.venv/bin:$PATH" STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

USER appuser

EXPOSE 8501

CMD ["sh", "-c", "exec streamlit run inicio_mediflow.py --server.address=0.0.0.0 --server.port=${PORT:-8501}"]