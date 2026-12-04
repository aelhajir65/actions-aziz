"""
casa_feed.py - Extracteur des cours de la Bourse de Casablanca (source primaire)

Source : page officielle https://www.casablanca-bourse.com/live-market/actions
Les cours y sont intégrés dans un bloc JSON Drupal :
    <script type="application/json" data-drupal-selector="drupal-settings-json">
    -> live_market.actions[]  (symbol, dernierCours, reference, variation, volume...)
    -> live_market.session    (status open/closed, timestamp de la séance)

Flux non officiel : il peut changer à la prochaine refonte du site.

Prérequis :  py -m pip install requests pip-system-certs tzdata

Usage :
    py casa_feed.py                         -> une extraction, écrit cours.json
    py casa_feed.py --loop 60               -> extraction toutes les 60 s pendant la séance
    Options du workflow GitHub :
      --out site/cours.json                 -> fichier des cours
      --history data/history.json           -> ajoute les cours de clôture une fois la séance terminée
      --intraday site/intraday.json         -> points de la séance du jour (toutes les exécutions)
      --intraday-prev prev_intraday.json    -> points déjà publiés, à compléter
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

URL = "https://www.casablanca-bourse.com/live-market/actions"
SUIVIS = []                              # [] = toutes les valeurs (nécessaire pour l'écran Marché)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}
TZ = ZoneInfo("Africa/Casablanca")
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
    lm = json.loads(m.group(1)).get("live_market", {})
    actions = lm.get("actions")
    if not actions:
        raise RuntimeError("live_market.actions vide ou absent")

    sess = lm.get("session") or {}
    ts = sess.get("timestamp")
    seance = datetime.fromtimestamp(ts, TZ).date().isoformat() if ts else None

    stocks = []
    for a in actions:
        if SUIVIS and a.get("symbol") not in SUIVIS:
            continue
        stocks.append({
            "symbol": a.get("symbol"),
            "nom": (a.get("emetteur") or {}).get("fr"),
            "dernierCours": a.get("dernierCours"),
            "reference": a.get("reference"),
            "variation": a.get("variation"),             # en %
            "volume": a.get("volume"),
            "statut": (a.get("statut") or {}).get("fr"),   # T = traité, NT = non traité
        })
    return {"timestamp": datetime.now(TZ).isoformat(timespec="seconds"),
            "source": URL, "seance": seance, "seance_statut": sess.get("status"),
            "nb_valeurs_site": len(actions), "stocks": stocks}


def lire_json(chemin, defaut):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def ecrire_json(chemin, obj, compact=False):
    os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        if compact:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(obj, f, ensure_ascii=False, indent=2)


def maj_historique(data, chemin):
    """Ajoute les cours de clôture de la séance, une seule fois, quand elle est terminée."""
    jour = data.get("seance")
    if not jour or data.get("seance_statut") != "closed":
        return False
    h = lire_json(chemin, {"dates": [], "close": {}})
    if jour in h["dates"]:
        return False
    i = len(h["dates"])
    h["dates"].append(jour)
    for s in data["stocks"]:
        col = h["close"].setdefault(s["symbol"], [])
        col.extend([None] * (i - len(col)))
        col.append(s["dernierCours"])
    for col in h["close"].values():
        col.extend([None] * (i + 1 - len(col)))
    ecrire_json(chemin, h, compact=True)
    print(f"Historique : clôture du {jour} ajoutée ({i + 1} séances)")
    return True


def maj_intraday(data, prev_chemin, chemin):
    """Ajoute un point à la courbe de la séance en cours ; garde la dernière séance sinon."""
    prev = lire_json(prev_chemin, {}) if prev_chemin else {}
    jour = data.get("seance")
    if data.get("seance_statut") == "open" and jour:
        if prev.get("date") != jour:
            prev = {"date": jour, "points": []}
        prev["points"].append({
            "t": datetime.now(TZ).strftime("%H:%M"),
            "p": {s["symbol"]: s["dernierCours"] for s in data["stocks"] if s["dernierCours"] is not None},
        })
    if not prev:
        prev = {"date": jour, "points": []}
    ecrire_json(chemin, prev, compact=True)


def en_seance():
    n = datetime.now(TZ)
    return n.weekday() < 5 and (9 * 60 + 30) <= n.hour * 60 + n.minute < (15 * 60 + 30)


def tour(args):
    data = extraire()
    ecrire_json(args.out, data)
    print(f"[{data['timestamp']}] {len(data['stocks'])} valeurs écrites dans {args.out} "
          f"(séance du {data['seance']}, {data['seance_statut']})")
    if args.history:
        maj_historique(data, args.history)
    if args.intraday:
        maj_intraday(data, args.intraday_prev, args.intraday)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="cours.json", help="fichier de sortie")
    ap.add_argument("--history", help="fichier d'historique des clôtures")
    ap.add_argument("--intraday", help="fichier des points de la séance")
    ap.add_argument("--intraday-prev", help="points déjà publiés")
    ap.add_argument("--loop", type=int, default=0, help="intervalle en secondes (0 = une fois)")
    args = ap.parse_args()

    if not args.loop:
        tour(args)
        sys.exit(0)

    print(f"Boucle toutes les {args.loop} s pendant la séance (Ctrl+C pour arrêter)")
    while True:
        try:
            if en_seance():
                tour(args)
            else:
                print(f"[{datetime.now(TZ):%H:%M}] Hors séance, en attente...")
        except Exception as e:
            print(f"ERREUR : {e}")
        time.sleep(max(30, args.loop))
