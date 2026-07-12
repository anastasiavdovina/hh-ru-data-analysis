import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
DATA_RAW = ROOT / "data" / "raw"
DATA_REFERENCE = ROOT / "data" / "reference"

USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36")
PAGE_LOAD_TIMEOUT = 60000
RETRIES = 3

SEARCH_URL = "https://hh.ru/search/vacancy"
BLOCK_RESOURCES = {"image", "media", "font"}

STATE_JS = r"""() => {
  const t = document.querySelector('template#HH-Lux-InitialState');
  let raw = t ? (t.content ? t.content.textContent : t.textContent) : null;
  if (!raw) return {error: 'no_state'};
  let d;
  try { d = JSON.parse(raw); } catch (e) { return {error: 'bad_json'}; }
  const vsr = d.vacancySearchResult;
  if (!vsr) return {error: 'no_vsr'};
  return {total: vsr.totalResults || 0, vacancies: vsr.vacancies || []};
}"""


def get_proxy():
    server = os.environ.get("HH_PROXY_SERVER")
    if not server:
        return None
    return {
        "server": server,
        "username": os.environ.get("HH_PROXY_USER"),
        "password": os.environ.get("HH_PROXY_PASS"),
    }


def raw_path(role, area, page_num):
    return DATA_RAW / f"role-{role}_area-{area}_page-{page_num:02d}.json"


def fetch_search_page(page, role, area, page_num, delay):
    url = (f"{SEARCH_URL}?professional_role={role}&area={area}"
           f"&page={page_num}&hhtmFrom=vacancy_search_list")
    for attempt in range(1, RETRIES + 1):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=PAGE_LOAD_TIMEOUT)
            page.wait_for_timeout(1500)
            res = page.evaluate(STATE_JS)
            if res and not res.get("error"):
                return res
            reason = res.get("error", "none") if res else "none"
        except Exception as e:
            reason = f"exc:{type(e).__name__}"
        print(f"attempt {attempt}/{RETRIES} failed ({reason})")
        time.sleep(delay * attempt)
    return None


def load_all_role_ids():
    path = DATA_REFERENCE / "professional_roles_flat.json"
    if not path.exists():
        raise SystemExit("No roles reference found. Run first: python -m src.reference")
    return [r["id"] for r in json.loads(path.read_text(encoding="utf-8"))]


def collect(areas, roles, max_pages, target, delay):
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    proxy = get_proxy()
    if not proxy:
        raise SystemExit("Proxy is not set")

    total_saved = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            proxy=proxy,
            args=["--disable-blink-features=AutomationControlled"],
        )
        ctx = browser.new_context(user_agent=USER_AGENT, locale="ru-RU",
                                  viewport={"width": 1366, "height": 900})
        ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")
        page = ctx.new_page()
        page.route("**/*", lambda r: (r.abort() if r.request.resource_type in BLOCK_RESOURCES
                                      else r.continue_()))
        try:
            for ri, role in enumerate(roles, 1):
                print(f"role {role} ({ri}/{len(roles)})")
                for area in areas:
                    for page_num in range(max_pages):
                        rp = raw_path(role, area, page_num)
                        if rp.exists():
                            total_saved += len(json.loads(rp.read_text(encoding="utf-8")))
                            continue
                        res = fetch_search_page(page, role, area, page_num, delay)
                        if res is None:
                            print(f"    area {area} page {page_num}: skipped after retries")
                            break
                        vacs = res["vacancies"]
                        if not vacs:
                            break
                        rp.write_text(json.dumps(vacs, ensure_ascii=False), encoding="utf-8")
                        total_saved += len(vacs)
                        total = res["total"]
                        last = min(max_pages, -(-min(total, 2000) // 50))
                        print(f"    area {area} page {page_num}: +{len(vacs)} "
                              f"(found {total}) | total collected {total_saved}")
                        if page_num + 1 >= last:
                            break
                        time.sleep(delay)
                if target and total_saved >= target:
                    print(f"\nTarget reached: {target} (collected {total_saved})")
                    return total_saved
        finally:
            browser.close()
    return total_saved


def main():
    areas = [1, 2, 3, 4, 88, 53] 

    missing_categories = {
        "Финансы, бухгалтерия", "Юристы", "Управление персоналом, тренинги",
        "Розничная торговля", "Страхование",
        "Спортивные клубы, фитнес, салоны красоты", "Другое",
    }
    flat = json.loads((DATA_REFERENCE / "professional_roles_flat.json").read_text(encoding="utf-8"))
    roles = [r["id"] for r in flat if r["category"] in missing_categories]

    max_pages = 10
    target = 0
    delay = 1.5

    print(f"areas: {len(areas)} {areas} | roles: {len(roles)} | max pages/query: {max_pages}\n")
    n = collect(areas, roles, max_pages, target, delay)
    print(f"\nTOTAL in data/raw/: {n} vacancies")


if __name__ == "__main__":
    main()
