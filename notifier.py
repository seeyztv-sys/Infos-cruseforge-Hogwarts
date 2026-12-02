#!/usr/bin/env python3
"""
Publie sur un salon Discord chaque nouveau mod Hogwarts Legacy sorti sur CurseForge.

Variables d'environnement :
  CF_API_KEY           (obligatoire) clé API CurseForge (console.curseforge.com)
  DISCORD_WEBHOOK_URL  (obligatoire) URL du webhook du salon Discord
  CF_GAME_SLUG         (optionnel)   jeu à suivre, par défaut "hogwarts-legacy"
  CF_GAME_ID           (optionnel)   id du jeu, si tu le connais (évite la recherche)
  STATE_FILE           (optionnel)   fichier des mods déjà vus, par défaut seen_mods.json

N'utilise que la bibliothèque standard de Python : rien à installer.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.curseforge.com"
USER_AGENT = "hogwarts-mods-discord-notifier/1.0"
GAME_SLUG = os.environ.get("CF_GAME_SLUG", "hogwarts-legacy")
STATE_FILE = Path(os.environ.get("STATE_FILE", "seen_mods.json"))
PAGE_SIZE = 50          # nombre de mods récents regardés à chaque passage
MAX_POSTS_PER_RUN = 10  # évite d'inonder le salon d'un coup
MAX_SEEN = 3000         # taille max de la mémoire des mods vus
EMBED_COLOR = 0xF16436  # orange CurseForge


# ---------- CurseForge ----------

def cf_get(path, params=None):
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "x-api-key": os.environ["CF_API_KEY"],
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def find_game_id():
    if os.environ.get("CF_GAME_ID"):
        return int(os.environ["CF_GAME_ID"])
    index = 0
    while True:
        data = cf_get("/v1/games", {"index": index, "pageSize": 50})
        games = data.get("data", [])
        for game in games:
            if game.get("slug") == GAME_SLUG:
                return game["id"]
        pagination = data.get("pagination", {})
        index += pagination.get("resultCount", len(games))
        if not games or index >= pagination.get("totalCount", 0):
            break
    sys.exit(f"Jeu « {GAME_SLUG} » introuvable sur l'API CurseForge.")


def latest_mods(game_id):
    # sortField 11 = date de sortie, du plus récent au plus ancien
    data = cf_get("/v1/mods/search", {
        "gameId": game_id,
        "sortField": 11,
        "sortOrder": "desc",
        "pageSize": PAGE_SIZE,
    })
    mods = data.get("data", [])
    mods.sort(key=lambda m: m.get("dateCreated") or "", reverse=True)
    return mods


# ---------- Discord ----------

def build_message(mod):
    authors = ", ".join(a.get("name", "") for a in mod.get("authors", []) if a.get("name"))
    categories = ", ".join(c.get("name", "") for c in mod.get("categories", []) if c.get("name"))
    url = (mod.get("links") or {}).get("websiteUrl") or ""
    logo = (mod.get("logo") or {}).get("thumbnailUrl") or (mod.get("logo") or {}).get("url")

    embed = {
        "title": mod.get("name", "Nouveau mod")[:256],
        "description": (mod.get("summary") or "")[:4000],
        "color": EMBED_COLOR,
        "footer": {"text": "CurseForge · Hogwarts Legacy"},
    }
    if url:
        embed["url"] = url
    if authors:
        embed["author"] = {"name": f"Par {authors}"[:256]}
    if logo:
        embed["thumbnail"] = {"url": logo}
    if categories:
        embed["fields"] = [{"name": "Catégories", "value": categories[:1024], "inline": True}]
    if mod.get("dateCreated"):
        embed["timestamp"] = mod["dateCreated"]

    return {
        "content": "🆕 **Nouveau mod Hogwarts Legacy !**",
        "embeds": [embed],
        "allowed_mentions": {"parse": []},
    }


def post_to_discord(payload):
    body = json.dumps(payload).encode("utf-8")
    for _ in range(5):
        req = urllib.request.Request(
            os.environ["DISCORD_WEBHOOK_URL"],
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        )
        try:
            with urllib.request.urlopen(req, timeout=30):
                return
        except urllib.error.HTTPError as err:
            if err.code == 429:  # trop de messages : Discord dit combien attendre
                try:
                    wait = float(json.load(err).get("retry_after", 2))
                except Exception:
                    wait = 2
                time.sleep(wait + 0.5)
                continue
            raise
    raise RuntimeError("Discord refuse toujours le message après plusieurs essais.")


# ---------- Mémoire des mods déjà vus ----------

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return None


def save_state(seen):
    STATE_FILE.write_text(
        json.dumps({"seen": seen[-MAX_SEEN:]}, indent=0) + "\n", encoding="utf-8"
    )


# ---------- Programme principal ----------

def main():
    for var in ("CF_API_KEY", "DISCORD_WEBHOOK_URL"):
        if not os.environ.get(var):
            sys.exit(f"Variable manquante : {var}")

    game_id = find_game_id()
    mods = latest_mods(game_id)
    state = load_state()

    if state is None:
        # Premier lancement : on mémorise tout, et on publie seulement
        # le mod le plus récent pour vérifier que ça marche.
        seen = [m["id"] for m in mods]
        if mods:
            post_to_discord(build_message(mods[0]))
        save_state(seen)
        print(f"Premier lancement : {len(seen)} mods mémorisés, 1 message de test envoyé.")
        return

    seen = list(state.get("seen", []))
    seen_set = set(seen)
    new_mods = [m for m in mods if m["id"] not in seen_set]
    new_mods.reverse()  # du plus ancien au plus récent
    to_post = new_mods[-MAX_POSTS_PER_RUN:]
    skipped = new_mods[:-MAX_POSTS_PER_RUN] if len(new_mods) > MAX_POSTS_PER_RUN else []

    posted = 0
    try:
        for mod in skipped:
            seen.append(mod["id"])
        for mod in to_post:
            post_to_discord(build_message(mod))
            seen.append(mod["id"])
            posted += 1
            time.sleep(1)
    finally:
        save_state(seen)

    print(f"{posted} nouveau(x) mod(s) publié(s) sur Discord.")


if __name__ == "__main__":
    main()
