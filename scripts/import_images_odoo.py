#!/usr/bin/env python3
"""
Extrait les photos produits d'un fichier Excel (.xlsx) et les envoie dans Odoo via XML-RPC.

Les codes produits dans l'ordre des lignes Excel (ligne 2 = 1er produit) sont lus depuis
la colonne `default_code` d'un fichier CSV externe (aucune reference produit en dur).

Configuration via .env (voir .env.example) ou arguments CLI :
    python3 scripts/import_images_odoo.py
    python3 scripts/import_images_odoo.py --xlsx data/tarif.xlsx --codes-csv data/products_import.csv
"""

from __future__ import annotations

import argparse
import base64
import csv
import os
import xml.etree.ElementTree as ET
import xmlrpc.client
import zipfile
from pathlib import Path

from odoo_env import get_config, load_dotenv, resolve_path

NS = {
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def charger_codes_par_ligne(csv_path: Path) -> list[str]:
    """Charge la liste ordonnee des `default_code` depuis un CSV d'import produits."""
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "default_code" not in reader.fieldnames:
            raise SystemExit(f"Colonne 'default_code' introuvable dans {csv_path}")
        return [row["default_code"].strip() for row in reader if row.get("default_code", "").strip()]


def extraire_images(xlsx_path: Path, codes_par_ligne: list[str], first_data_row: int = 2) -> dict[str, tuple[str, bytes]]:
    """Retourne {code_produit: (nom_fichier, bytes_image)} en lisant les ancres du dessin Excel."""
    with zipfile.ZipFile(xlsx_path) as z:
        rels = ET.fromstring(z.read("xl/drawings/_rels/drawing1.xml.rels"))
        rid_vers_media = {
            rel.get("Id"): rel.get("Target").replace("../", "xl/")
            for rel in rels.findall("rel:Relationship", NS)
        }
        drawing = ET.fromstring(z.read("xl/drawings/drawing1.xml"))

        images: dict[str, tuple[str, bytes]] = {}
        for anchor in drawing:
            row = anchor.find("xdr:from/xdr:row", NS)
            blip = anchor.find(".//a:blip", NS)
            if row is None or blip is None:
                continue
            excel_row = int(row.text) + 1  # ancre 0-based -> ligne Excel 1-based
            idx = excel_row - first_data_row
            if not (0 <= idx < len(codes_par_ligne)):
                continue
            rid = blip.get("{%s}embed" % NS["r"])
            media = rid_vers_media.get(rid)
            if media:
                images[codes_par_ligne[idx]] = (os.path.basename(media), z.read(media))
    return images


def envoyer_vers_odoo(
    images: dict[str, tuple[str, bytes]],
    odoo_url: str,
    odoo_db: str,
    odoo_user: str,
    odoo_password: str,
) -> None:
    common = xmlrpc.client.ServerProxy(f"{odoo_url}/xmlrpc/2/common")
    uid = common.authenticate(odoo_db, odoo_user, odoo_password, {})
    if not uid:
        raise SystemExit("Echec authentification Odoo : verifie ODOO_DB / ODOO_USER / ODOO_PASSWORD")
    models = xmlrpc.client.ServerProxy(f"{odoo_url}/xmlrpc/2/object")

    ok, ko = 0, []
    for code, (fname, data) in images.items():
        ids = models.execute_kw(
            odoo_db,
            uid,
            odoo_password,
            "product.template",
            "search",
            [[["default_code", "=", code]]],
        )
        if not ids:
            ko.append((code, "produit introuvable dans Odoo"))
            continue
        b64 = base64.b64encode(data).decode()
        models.execute_kw(
            odoo_db,
            uid,
            odoo_password,
            "product.template",
            "write",
            [ids, {"image_1920": b64}],
        )
        ok += 1
        print(f"  OK  {code:22s} <- {fname}")
    print(f"\n{ok} images envoyees, {len(ko)} erreurs")
    for code, err in ko:
        print(f"  KO  {code}: {err}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extrait les images d'un fichier Excel et les importe dans Odoo via XML-RPC."
    )
    parser.add_argument("--xlsx", dest="xlsx_path", help="Chemin du fichier Excel (defaut: TARIFF_XLSX_PATH)")
    parser.add_argument(
        "--codes-csv",
        dest="codes_csv",
        help="CSV contenant la colonne default_code dans l'ordre des lignes (defaut: PRODUCTS_CSV_PATH)",
    )
    parser.add_argument(
        "--first-row",
        type=int,
        default=2,
        help="Numero de la 1re ligne produit dans Excel (defaut: 2)",
    )
    parser.add_argument("--url", help="URL Odoo (defaut: ODOO_URL ou http://localhost:8069)")
    parser.add_argument("--db", help="Nom de la base Odoo (defaut: ODOO_DB)")
    parser.add_argument("--user", help="Utilisateur Odoo (defaut: ODOO_USER)")
    parser.add_argument("--password", help="Mot de passe ou cle API Odoo (defaut: ODOO_PASSWORD)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Extrait les images localement sans envoyer de requete a Odoo.",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    xlsx_path = resolve_path(get_config("TARIFF_XLSX_PATH", args.xlsx_path))
    codes_csv = resolve_path(get_config("PRODUCTS_CSV_PATH", args.codes_csv))

    if not xlsx_path.is_file():
        raise SystemExit(f"Fichier Excel introuvable : {xlsx_path}")
    if not codes_csv.is_file():
        raise SystemExit(f"Fichier CSV codes introuvable : {codes_csv}")

    codes_par_ligne = charger_codes_par_ligne(codes_csv)
    images = extraire_images(xlsx_path, codes_par_ligne, first_data_row=args.first_row)
    print(f"{len(images)} images extraites du fichier Excel ({len(codes_par_ligne)} codes charges)\n")

    manquants = [c for c in codes_par_ligne if c not in images]
    if manquants:
        print("Produits SANS image dans le Excel :", ", ".join(manquants), "\n")

    if args.dry_run:
        print("Dry-run termine (aucun appel Odoo).")
        return

    odoo_url = get_config("ODOO_URL", args.url, default="http://localhost:8069")
    odoo_db = get_config("ODOO_DB", args.db)
    odoo_user = get_config("ODOO_USER", args.user)
    odoo_password = get_config("ODOO_PASSWORD", args.password)

    envoyer_vers_odoo(images, odoo_url, odoo_db, odoo_user, odoo_password)


if __name__ == "__main__":
    main()
