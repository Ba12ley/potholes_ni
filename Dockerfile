FROM python:3.13-slim-bookworm

WORKDIR /potholes_ni

COPY --from=ghcr.io/astral-sh/uv:0.8.14 /uv /uvx /bin/

# Install dependencies first so code changes don't invalidate this layer
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY . .
ENV PATH="/potholes_ni/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "main:api", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "15"]
