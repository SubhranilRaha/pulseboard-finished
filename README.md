# PulseBoard

A small self-hosted uptime monitor. Add a website, and PulseBoard checks it every 60 seconds and shows whether it is up, how fast it answers, and its uptime over the last 24 hours.

It is the demo project of a GitHub Actions workshop, so it is kept small enough to understand in 10 minutes.

> **Warning:** PulseBoard has no login. Anyone who can open it can add and delete monitors, and make your server send requests to any address. Do not put it on the public internet.

## How it works

```mermaid
flowchart LR
    user([Browser]) -->|":8080"| frontend["frontend<br/>nginx + React"]
    frontend -->|/api| backend["backend<br/>FastAPI + checker"]
    backend --> db[(PostgreSQL)]
    backend -->|every 60 seconds| sites([Your websites])
```

- The **frontend** is one React page. nginx serves it and passes `/api` on to the backend. The page refreshes every 10 seconds.
- The **backend** is the API. The **checker** is a background task inside it.
- A 2xx or 3xx answer within 5 seconds is **UP**. Anything else is **DOWN**. Redirects are not followed.
- Checks are deleted after 7 days.

## Quick start with Docker

You need [Git](https://git-scm.com/downloads) and [Docker Desktop](https://www.docker.com/products/docker-desktop/). On Windows, Docker Desktop uses WSL 2.

All commands in this README are the same in PowerShell, macOS and Linux unless both versions are shown.

1. **Fork**: open <https://github.com/SubhranilRaha/pulseboard> and click **Fork**.
2. **Clone your fork**. Replace `YOUR-USERNAME`:

   ```
   git clone https://github.com/YOUR-USERNAME/pulseboard.git
   cd pulseboard
   ```

3. **Start** Docker Desktop, then run:

   ```
   docker compose up --build
   ```

4. Open <http://localhost:8080> and add a monitor, for example `https://example.com`.

Press `Ctrl+C` to stop. Then:

| Command | What it does |
|---|---|
| `docker compose down` | Removes the containers and keeps your data |
| `docker compose down -v` | Removes the containers **and deletes your data** |

The API documentation is at <http://localhost:8080/api/docs>.

**To see your commit in the footer**, set `GIT_SHA` first. The app shows its first 7 characters.

PowerShell:

```powershell
$env:GIT_SHA = git rev-parse HEAD
docker compose up --build
```

macOS/Linux:

```bash
GIT_SHA=$(git rev-parse HEAD) docker compose up --build
```

## Settings

No settings are required. To change one for Docker Compose, copy `.env.example` to `.env` and edit the copy. Git ignores `.env`.

| Backend variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `sqlite:///pulseboard.db` | Database address. Docker and Kubernetes set it to PostgreSQL. |
| `APP_ENV` | `local` | Environment name in the footer |
| `APP_VERSION` | `dev` | Version in the footer (Docker build argument) |
| `GIT_SHA` | `unknown` | Commit in the footer (Docker build argument) |
| `CHECK_INTERVAL_SECONDS` | `60` | Seconds between checks |
| `CHECKER_ENABLED` | `true` | `false` turns the background checker off |

## Run without Docker

You need [Python](https://www.python.org/downloads/) 3.13 or 3.14, and [Node.js](https://nodejs.org/) 24 (24.15 or newer) or 26. You do not need PostgreSQL: the backend uses a local SQLite file.

### Terminal 1: backend

Start in the `pulseboard` folder.

PowerShell (use `py -3.13` if you have Python 3.13):

```powershell
cd backend
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

macOS/Linux:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

### Terminal 2: frontend

Start in the `pulseboard` folder.

```
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>.

## Lint, test and build

### Backend

Run these in `backend/`, with the virtual environment active (see above).

```
ruff check .
ruff format --check .
pytest -m "not integration" --cov=app --cov-report=term --cov-report=html
```

The unit tests need no Docker, internet or PostgreSQL. The HTML coverage report is `backend/htmlcov/index.html`. To fix formatting, run `ruff format .`

**Integration tests** need a real PostgreSQL. This starts a temporary one:

```
docker run --rm -d --name pulseboard-test-db -e POSTGRES_PASSWORD=test -p 5433:5432 postgres:18.7-alpine
```

Wait a few seconds, then run the tests in `backend/`.

PowerShell:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres:test@localhost:5433/postgres"
pytest -m integration
```

macOS/Linux:

```bash
export TEST_DATABASE_URL="postgresql+psycopg://postgres:test@localhost:5433/postgres"
pytest -m integration
```

Without `TEST_DATABASE_URL` these tests are skipped. Never point it at a database you want to keep, because the tests delete the PulseBoard tables. Stop the temporary database with `docker stop pulseboard-test-db`.

### Frontend

Run these in `frontend/`.

```
npm ci
npm run lint
npm test
npm run build
```

### Docker images

Run these in the `pulseboard` folder. `docker compose build` builds both images. To build them one by one:

```
docker build -t pulseboard-backend:local --build-arg APP_VERSION=1.0.0 --build-arg GIT_SHA=YOUR-COMMIT-SHA backend
docker build -t pulseboard-frontend:local frontend
```

## Deploy to Kubernetes with kind

[kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) runs a Kubernetes cluster inside Docker. You also need [kubectl](https://kubernetes.io/docs/tasks/tools/). Run these commands in the `pulseboard` folder.

1. Build the images, create a cluster and load the images into it:

   ```
   docker compose build
   kind create cluster --name pulseboard
   kind load docker-image pulseboard-backend:local pulseboard-frontend:local --name pulseboard
   ```

2. Create the namespace and the database password. The password is not in this repo. Use your own, with letters and digits only:

   ```
   kubectl apply -f k8s/overlays/staging/namespace.yaml
   kubectl -n pulseboard-staging create secret generic pulseboard-db --from-literal=password=YOURPASSWORD
   ```

3. Deploy, and wait until the backend and frontend are ready:

   ```
   kubectl apply -k k8s/overlays/staging
   kubectl -n pulseboard-staging rollout status deployment/backend
   kubectl -n pulseboard-staging rollout status deployment/frontend
   ```

4. Open a connection to the dashboard and keep it running. Then open <http://localhost:8081>:

   ```
   kubectl -n pulseboard-staging port-forward service/frontend 8081:8080
   ```

For production, replace `staging` with `production` in every command. Both can run in the same cluster.

Delete the cluster with `kind delete cluster --name pulseboard`.

**Use images from a registry.** A pipeline can do this with [kustomize](https://kubectl.docs.kubernetes.io/installation/kustomize/), in `k8s/overlays/staging/`:

```
kustomize edit set image pulseboard-backend=REGISTRY/pulseboard-backend:TAG
kustomize edit set image pulseboard-frontend=REGISTRY/pulseboard-frontend:TAG
```

The database uses temporary storage, for demo use only. Its data is lost when its pod is replaced.

## Terraform

`terraform/` describes two AWS ECR repositories for the Docker images. They scan images on push and keep the last 10. The default region is `ap-south-1` (variable `aws_region`).

These checks need [Terraform](https://developer.hashicorp.com/terraform/install) 1.10 or newer, but no AWS account. Run them in `terraform/`:

```
terraform init -backend=false
terraform fmt -check
terraform validate
```

`terraform apply` would create real AWS resources that can cost money. The checks above do not.

## Folder structure

```
pulseboard/
├── backend/             FastAPI app
│   ├── app/
│   │   ├── main.py      API routes and startup
│   │   ├── checker.py   checks websites, runs in the background
│   │   ├── uptime.py    calculates the uptime percentage
│   │   ├── models.py    database tables
│   │   ├── schemas.py   API input and output
│   │   ├── database.py  database connection
│   │   └── config.py    settings
│   └── tests/
├── frontend/            React app
│   ├── src/
│   │   ├── App.tsx      the page
│   │   ├── api.ts       calls to the backend
│   │   └── components/
│   └── nginx.conf       serves the page, passes /api to the backend
├── k8s/
│   ├── base/            shared by all environments
│   └── overlays/        staging and production
├── terraform/           AWS ECR repositories
├── docker-compose.yml   runs everything locally
└── Makefile             optional shortcuts for macOS and Linux
```

## Make shortcuts (optional, macOS and Linux)

| Command | What it does |
|---|---|
| `make up` / `make down` | Start or stop Docker Compose |
| `make test` | Backend unit tests and frontend tests |
| `make test-integration` | Integration tests with a temporary PostgreSQL |
| `make lint` | Lint backend and frontend |
| `make kind-up` / `make kind-down` | Deploy staging to a new kind cluster, or delete the cluster |

## Troubleshooting

### All systems

| Problem | Solution |
|---|---|
| `Cannot connect to the Docker daemon` | Start Docker Desktop and wait until it says it is running. |
| `port is already allocated` or `address already in use` | Another program uses port 8080. Stop it, or change `"8080:8080"` to `"8090:8080"` in `docker-compose.yml` and open <http://localhost:8090>. |
| A monitor for `http://localhost:...` is DOWN | Inside a container, `localhost` is the container itself. With Docker Desktop, use `http://host.docker.internal:PORT`. |
| `password authentication failed` after changing `POSTGRES_PASSWORD` | The old database keeps the old password. `docker compose down -v` deletes it **with all data**. |
| Kubernetes: `ErrImagePull` or `ImagePullBackOff` | The images are not in the cluster. Run the `kind load docker-image` command again. |
| Kubernetes: `CreateContainerConfigError` | The `pulseboard-db` secret is missing. See step 2 of the kind section. |
| Kubernetes: the dashboard cannot reach the API after the database pod was replaced | The new database is empty. Run `kubectl -n pulseboard-staging rollout restart deployment/backend` to create the tables again. |

### Windows

**Docker is not running.** The error mentions `docker_engine`, `dockerDesktopLinuxEngine` or `The system cannot find the file specified`. Start Docker Desktop from the Start menu and wait until it is running.

**WSL 2 is not enabled.** Open PowerShell **as Administrator**, run the command below, restart Windows, and start Docker Desktop again. If it still fails, virtualization may be turned off in the BIOS/UEFI settings.

```powershell
wsl --install
```

If WSL is already installed but old, run `wsl --update`.

**Port 8080 is in use.** This shows the program that uses it:

```powershell
Get-Process -Id (Get-NetTCPConnection -LocalPort 8080 -State Listen).OwningProcess
```

**Line-ending errors**, such as `\r: command not found`, `no such file or directory` for a file that exists, or every file shown as changed. This repo forces LF line endings, so this normally means that an editor or a ZIP download changed them. Clone again with `git clone`. In VS Code, the bottom bar must say `LF`, not `CRLF`.

**`Activate.ps1 cannot be loaded because running scripts is disabled`.** Allow scripts in this PowerShell window only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**`py` is not recognized.** Use `python` instead, and check that `python --version` shows 3.13 or 3.14.

**Windows on ARM.** The PostgreSQL driver has no ARM version for Windows. Use Docker, or install the 64-bit (x64) version of Python.

## Updating dependencies

For maintainers. `requirements.txt`, `requirements-dev.txt`, `package-lock.json` and `.terraform.lock.hcl` are lock files that work on Windows, macOS and Linux.

- **Python**: edit the `.in` files, install [uv](https://docs.astral.sh/uv/), then run in `backend/`:

  ```
  uv pip compile --universal --python-version 3.13 requirements.in -o requirements.txt
  uv pip compile --universal --python-version 3.13 -c requirements.txt requirements-dev.in -o requirements-dev.txt
  ```

- **Node.js**: run `npm install --save-exact PACKAGE@VERSION` in `frontend/`.
- **Terraform**: run in `terraform/`:

  ```
  terraform init -backend=false -upgrade
  terraform providers lock -platform=windows_amd64 -platform=linux_amd64 -platform=darwin_arm64 -platform=darwin_amd64
  ```

## License

[MIT](LICENSE)
