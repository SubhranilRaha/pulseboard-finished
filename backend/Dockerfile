# Stage 1: install the dependencies into a virtual environment.
FROM python:3.14.9-slim AS build
WORKDIR /srv
RUN python -m venv /srv/venv
COPY requirements.txt .
RUN /srv/venv/bin/pip install --no-cache-dir -r requirements.txt

# Stage 2: copy only what the app needs to run.
FROM python:3.14.9-slim
WORKDIR /srv
ENV PATH="/srv/venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY --from=build /srv/venv /srv/venv
COPY app ./app

# Set with "docker build --build-arg". They come last because they change often,
# and every layer after a change has to be built again.
ARG APP_VERSION=dev
ARG GIT_SHA=unknown
ENV APP_VERSION=$APP_VERSION GIT_SHA=$GIT_SHA

# A user without root rights. Kubernetes needs numbers, not names.
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
