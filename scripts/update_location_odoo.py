#!/usr/bin/env python3
"""
Injecte les mensualites et durees d'amortissement dans Odoo (champs x_mensualite / x_amorti_mois)
a partir d'un fichier CSV.

Configuration via .env (voir .env.example) ou arguments CLI :
    python3 scripts/update_location_odoo.py
    python3 scripts/update_location_odoo.py --csv data/location_update.csv
"""

from __future__ import annotations

import argparse
import csv
import xmlrpc.client

from odoo_env import get_config, load_dotenv, resolve_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Met a jour x_mensualite et x_amorti_mois sur product.template via XML-RPC."
    )
    parser.add_argument("--csv", dest="csv_path", help="Chemin du CSV (defaut: LOCATION_CSV_PATH)")
    parser.add_argument("--url", help="URL Odoo (defaut: ODOO_URL ou http://localhost:8069)")
    parser.add_argument("--db", help="Nom de la base Odoo (defaut: ODOO_DB)")
    parser.add_argument("--user", help="Utilisateur Odoo (defaut: ODOO_USER)")
    parser.add_argument("--password", help="Mot de passe ou cle API Odoo (defaut: ODOO_PASSWORD)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valide le CSV localement sans envoyer de requete a Odoo.",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    csv_path = resolve_path(get_config("LOCATION_CSV_PATH", args.csv_path))
    if not csv_path.is_file():
        raise SystemExit(f"Fichier CSV introuvable : {csv_path}")

    with csv_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if args.dry_run:
        for row in rows:
            print(
                f"  DRY {row['default_code']:22s} "
                f"mensualite={float(row['x_mensualite'])} amorti={int(row['x_amorti_mois'])} mois"
            )
        print(f"\n{len(rows)} lignes validees (dry-run, aucun appel Odoo).")
        return

    odoo_url = get_config("ODOO_URL", args.url, default="http://localhost:8069")
    odoo_db = get_config("ODOO_DB", args.db)
    odoo_user = get_config("ODOO_USER", args.user)
    odoo_password = get_config("ODOO_PASSWORD", args.password)

    common = xmlrpc.client.ServerProxy(f"{odoo_url}/xmlrpc/2/common")
    uid = common.authenticate(odoo_db, odoo_user, odoo_password, {})
    if not uid:
        raise SystemExit("Echec authentification : verifie ODOO_DB / ODOO_USER / ODOO_PASSWORD")
    models = xmlrpc.client.ServerProxy(f"{odoo_url}/xmlrpc/2/object")

    ok, ko = 0, []
    for row in rows:
        code = row["default_code"]
        ids = models.execute_kw(
            odoo_db,
            uid,
            odoo_password,
            "product.template",
            "search",
            [[["default_code", "=", code]]],
        )
        if not ids:
            ko.append(code)
            continue
        models.execute_kw(
            odoo_db,
            uid,
            odoo_password,
            "product.template",
            "write",
            [
                ids,
                {
                    "x_mensualite": float(row["x_mensualite"]),
                    "x_amorti_mois": int(row["x_amorti_mois"]),
                },
            ],
        )
        ok += 1
        print(f"  OK  {code:22s} mensualite={row['x_mensualite']} amorti={row['x_amorti_mois']} mois")

    print(f"\n{ok} produits mis a jour, {len(ko)} introuvables")
    if ko:
        print("Introuvables :", ", ".join(ko))


if __name__ == "__main__":
    main()
