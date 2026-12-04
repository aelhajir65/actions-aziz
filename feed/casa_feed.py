"""
casa_feed.py - Extracteur des cours de la Bourse de Casablanca (source primaire)

Source : page officielle https://www.casablanca-bourse.com/live-market/actions
Les cours y sont intégrés dans un bloc JSON Drupal :
    <script type="application/json" data-drupal-selector="drupal-settings-json">
    -> live_market.actions[]  (symbol, dernierCours, reference, variation, volume...)

Flux non officiel : il peut changer à la prochaine refonte du site.

Prérequis :  py -m pip install requests pip-system-certs

Usage :
    py casa_feed.py            -> une extraction, écrit cours.json
    py casa_feed.py --loop 60  -> extraction toutes les 60 s pendant la séance
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

URL = "https://www.casablanca-bourse.com/live-market/actions"
SUIVIS = []                              # [] = toutes les valeurs (nécessaire pour l'écran Marché)
SORTIE = "cours.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}
TZ = ZoneInfo("Africa/Casablanca")      # nécessite: py -m pip install tzdata (Windows)
RE_JSON = re.compile(
    r'<script type="application/json" data-drupal-selector="drupal-settings-json">(.*?)</script>',
    re.S,
)


def extraire():
    r = requests.get(URL, headers=UA, timeout=30)
    r.raise_for_status()
    m = RE_JSON.search(r.text)
    if not m:
        raise RuntimeError("Bloc drupal-settings-json introuvable : structure du site modifiée")
    actions = json.loads(m.group(1)).get("live_market", {}).get("actions")
    if not actions:
        raise RuntimeError("live_market.actions vide ou absent")

    stocks = []
    for a in actions:
        if SUIVIS and a.get("symbol") not in SUIVIS:
            continue
        stocks.append({
            "symbol": a.get("symbol"),
            "nom": (a.get("emetteur") or {}).get("fr"),
            "dernierCours": a.get("dernierCours"),
            "reference": a.get("reference"),
            "variation": a.get("variation"),          # en %
            "volume": a.get("volume"),
            "statut": (a.get("statut") or {}).get("fr"),  # T = traité, NT = non traité
        })
    return {"timestamp": datetime.now(TZ).isoformat(timespec="seconds"),
            "source": URL, "nb_valeurs_site": len(actions), "stocks": stocks}


def en_seance():
    n = datetime.now(TZ)
    return n.weekday() < 5 and (9 * 60 + 30) <= n.hour * 60 + n.minute < (15 * 60 + 30)


def tour():
    data = extraire()
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    ligne = " | ".join(
        f"{s['symbol']} {s['dernierCours']} ({(s['variation'] or 0):+.2f} %)" for s in data["stocks"]
    )
    print(f"[{data['timestamp']}] {len(data['stocks'])} valeurs écrites dans {SORTIE}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=SORTIE, help="fichier de sortie")
    ap.add_argument("--loop", type=int, default=0, help="intervalle en secondes (0 = une fois)")
    args = ap.parse_args()
    SORTIE = args.out

    if not args.loop:
        tour()
        sys.exit(0)

    print(f"Boucle toutes les {args.loop} s pendant la séance (Ctrl+C pour arrêter)")
    while True:
        try:
            if en_seance():
                tour()
            else:
                print(f"[{datetime.now(TZ):%H:%M}] Hors séance, en attente...")
        except Exception as e:
            print(f"ERREUR : {e}")
        time.sleep(max(30, args.loop))
