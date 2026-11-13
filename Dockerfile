FROM ghcr.io/astral-sh/uv:0.13.5-trixie-slim AS builder

ENV UV_PYTHON_INSTALL_DIR=/python \
  UV_PYTHON_PREFERENCE=only-managed \
  UV_COMPILE_BYTECODE=1 \
  UV_LINK_MODE=copy

WORKDIR /app

RUN --mount=type=bind,source=.python-version,target=.python-version \
  uv python install \
  && cd /python/cpython-*/ \
  && rm -rf include share lib/tcl* lib/tk* lib/itcl* lib/libtcl* \
  lib/python3.*/site-packages/pip* lib/python3.*/ensurepip \
  lib/python3.*/idlelib lib/python3.*/tkinter \
  bin/pip* bin/idle* bin/pydoc*

RUN --mount=type=cache,target=/root/.cache/uv \
  --mount=type=bind,source=.python-version,target=.python-version \
  --mount=type=bind,source=uv.lock,target=uv.lock \
  --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
  uv sync --frozen --no-dev --no-install-project

COPY .python-version pyproject.toml uv.lock README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --frozen --no-dev --no-editable

COPY alembic.ini ./
COPY migrations ./migrations


FROM gcr.io/distroless/cc-debian13:nonroot

COPY --from=builder /python /python
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/alembic.ini /app/alembic.ini
COPY --from=builder /app/migrations /app/migrations

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH" \
  PYTHONUNBUFFERED=1

EXPOSE 8000

ENTRYPOINT []
CMD ["uvicorn", "aegir_hotel.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
