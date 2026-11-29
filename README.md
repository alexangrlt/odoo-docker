# odoo-docker

[![Build and Push Odoo Image](https://github.com/alexangrlt/odoo-docker/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/alexangrlt/odoo-docker/actions/workflows/docker-publish.yml)

Containerized **Odoo 18** + **PostgreSQL 15** deployment stack with an automated **GitHub Actions CI/CD** pipeline publishing images to **GitHub Container Registry (GHCR)**.

---

## Architecture

```text
Browser (:8069) ──▶ Odoo 18 (custom image) ──▶ PostgreSQL 15 Alpine (healthchecked)
                         ├── ./addons  ──▶ /mnt/extra-addons
                         ├── ./config  ──▶ /etc/odoo
                         └── volumes   ──▶ odoo-web-data, odoo-db-data
```

## Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/alexangrlt/odoo-docker.git
cd odoo-docker
```

### 2. Configure environment variables
Copy the template and set your own credentials (`.env` is gitignored):
```bash
cp .env.example .env
```

### 3. Start the stack
```bash
docker compose up -d
```

Odoo is then available at `http://localhost:8069`.

### Pull the pre-built image directly
```bash
docker pull ghcr.io/alexangrlt/odoo-docker:latest
```

---

## Repository Structure

```text
.
├── .github/workflows/
│   └── docker-publish.yml   # CI/CD: Buildx + GHA cache + push to GHCR
├── addons/                  # Custom Odoo modules
├── config/
│   └── odoo.conf            # Odoo server configuration
├── examples/                # Fictional CSV templates for import scripts
├── scripts/                 # Odoo XML-RPC utility scripts (stdlib Python)
├── .dockerignore            # Keeps secrets and private data out of Docker builds
├── .env.example             # Environment variables template
├── docker-compose.yml       # Odoo 18 + PostgreSQL 15 orchestration
└── Dockerfile               # Custom Odoo 18 image definition
```

> Local private files (price lists, exports, quotes, PDFs) belong in `./data/`, which is excluded from both Git (`.gitignore`) and Docker builds (`.dockerignore`).

---

## Utility Scripts

Standard-library Python scripts in `scripts/` read their configuration from `.env` (or CLI flags) so no credentials or business files are hardcoded:

```bash
# Dry-run validation against sample CSV
python3 scripts/update_location_odoo.py --csv examples/location_update.example.csv --dry-run

# Update monthly rental / amortization fields in Odoo
python3 scripts/update_location_odoo.py

# Extract embedded product images from an Excel file and upload to Odoo
python3 scripts/import_images_odoo.py
```

---

## CI/CD Pipeline

On every push to `main` (or manual `workflow_dispatch`), GitHub Actions:
1. Builds the Docker image using **Docker Buildx** with GitHub Actions layer caching (`type=gha`).
2. Generates image tags automatically (`latest`, branch name, commit SHA) via `docker/metadata-action`.
3. Publishes the image to `ghcr.io/alexangrlt/odoo-docker`.

## Security Practices

- Secrets are kept out of version control via a local `.env` file (excluded in `.gitignore` and `.dockerignore`).
- Private business data (`data/`, `*.csv`, `*.xlsx`, `*.xlsm`, `*.pdf`) is gitignored by default; only explicit fictional samples under `examples/` are tracked.
- The CI/CD workflow uses scoped, least-privilege permissions (`contents: read`, `packages: write`) with the automatic `GITHUB_TOKEN`.
- PostgreSQL starts with a healthcheck before Odoo boots (`condition: service_healthy`).
