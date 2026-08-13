# odoo-docker

Deploiement Docker d'Odoo 18 avec pipeline CI/CD vers GitHub Container Registry (GHCR).

## Demarrage rapide

```bash
# 1. Cloner le depot
git clone https://github.com/alexangrlt/odoo-docker.git
cd odoo-docker

# 2. Creer le fichier .env avec vos secrets (jamais commite)
cat > .env << EOF
POSTGRES_USER=odoo
POSTGRES_PASSWORD=votre_mot_de_passe
POSTGRES_DB=postgres
ODOO_ADMIN_PASSWD=votre_mot_de_passe_admin
EOF

# 3. Lancer la stack
docker compose up -d

# 4. Acceder a Odoo
# http://localhost:8069
```

## Structure

```
.
├── .github/workflows/   # CI/CD : build & push vers GHCR
├── addons/              # Modules Odoo custom
├── config/              # Configuration Odoo
├── docker-compose.yml   # Orchestration Odoo + PostgreSQL
└── Dockerfile           # Image Odoo custom
```

## Securite

- Les secrets sont geres via un fichier `.env` local (ignore par git)
- Le workflow GitHub Actions utilise le `GITHUB_TOKEN` automatique
- Aucun credential n'est present dans le code

## CI/CD

A chaque push sur `main`, GitHub Actions :
1. Build l'image Docker
2. La pousse vers `ghcr.io/alexangrlt/odoo-docker`

## Image publiee

```bash
docker pull ghcr.io/alexangrlt/odoo-docker:latest
```
