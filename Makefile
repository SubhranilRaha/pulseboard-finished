# Shortcuts for macOS and Linux. They are optional: the README shows every
# command without make, including the PowerShell versions for Windows.

BIN := .venv/bin
KUBECTL := kubectl --context kind-pulseboard --namespace pulseboard-staging
TEST_DB := postgresql+psycopg://postgres:test@localhost:5433/postgres

.PHONY: up down test test-integration lint kind-up kind-down

up: ## Start everything on http://localhost:8080
	GIT_SHA=$$(git rev-parse HEAD) docker compose up --build

down:
	docker compose down

test: backend/.venv/installed frontend/node_modules/installed
	cd backend && $(BIN)/pytest -m "not integration" --cov=app --cov-report=term --cov-report=html
	cd frontend && npm test

test-integration: backend/.venv/installed
	docker run --rm -d --name pulseboard-test-db -e POSTGRES_PASSWORD=test -p 5433:5432 postgres:18.7-alpine
	until docker exec pulseboard-test-db pg_isready -h 127.0.0.1 -U postgres; do sleep 1; done
	cd backend && TEST_DATABASE_URL=$(TEST_DB) $(BIN)/pytest -m integration; \
		result=$$?; docker stop pulseboard-test-db; exit $$result

lint: backend/.venv/installed frontend/node_modules/installed
	cd backend && $(BIN)/ruff check . && $(BIN)/ruff format --check .
	cd frontend && npm run lint

kind-up: ## Deploy the staging environment to a new local kind cluster
	docker compose build
	kind create cluster --name pulseboard --wait 60s
	kind load docker-image pulseboard-backend:local pulseboard-frontend:local --name pulseboard
	kubectl --context kind-pulseboard apply -f k8s/overlays/staging/namespace.yaml
	$(KUBECTL) create secret generic pulseboard-db --from-literal=password=local-demo-only
	kubectl --context kind-pulseboard apply -k k8s/overlays/staging
	$(KUBECTL) rollout status deployment/db --timeout=180s
	$(KUBECTL) rollout status deployment/backend --timeout=180s
	$(KUBECTL) rollout status deployment/frontend --timeout=180s
	@echo "Now run: $(KUBECTL) port-forward service/frontend 8081:8080"
	@echo "and open http://localhost:8081"

kind-down:
	kind delete cluster --name pulseboard

# Install dependencies once, and again when a lock file changes.
backend/.venv/installed: backend/requirements-dev.txt
	cd backend && python3 -m venv .venv && $(BIN)/python -m pip install -r requirements-dev.txt
	touch $@

frontend/node_modules/installed: frontend/package-lock.json
	cd frontend && npm ci
	touch $@
