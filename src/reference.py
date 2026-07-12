import json
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA_REFERENCE = ROOT / "data" / "reference"
USER_AGENT = "hh-research/1.0 (anastasiavdovina21@gmail.com)"

AREAS_URL = "https://api.hh.ru/areas"
ROLES_URL = "https://api.hh.ru/professional_roles"
DICT_URL = "https://api.hh.ru/dictionaries"


def fetch(url):
    r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    r.raise_for_status()
    return r.json()


def save(name, obj):
    path = DATA_REFERENCE / name
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def flatten_roles(roles):
    flat = []
    for cat in roles.get("categories", []):
        for role in cat.get("roles", []):
            flat.append({"id": role["id"], "name": role["name"], "category": cat["name"]})
    return flat


def main():
    DATA_REFERENCE.mkdir(parents=True, exist_ok=True)

    areas = fetch(AREAS_URL)
    roles = fetch(ROLES_URL)
    dicts = fetch(DICT_URL)
    save("areas.json", areas)
    save("professional_roles.json", roles)
    save("dictionaries.json", dicts)

    flat = flatten_roles(roles)
    save("professional_roles_flat.json", flat)


if __name__ == "__main__":
    main()
