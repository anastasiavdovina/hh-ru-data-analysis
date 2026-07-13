import requests

HEADERS = {"User-Agent": "hh-research (anastasiavdovina21@gmail.com)"}

r = requests.get("https://api.hh.ru/dictionaries", headers=HEADERS, timeout=30)
print("dictionaries:", r.status_code)

r = requests.get(
    "https://api.hh.ru/vacancies",
    headers=HEADERS,
    params={"text": "python", "area": 113, "per_page": 1},
    timeout=30,
)
print("vacancies:", r.status_code)
if r.status_code == 200:
    print("OK, found vacancies:", r.json()["found"])
elif r.status_code == 403:
    print("403 no search access. Need a Russian IP (use a VPN).")
else:
    print(r.text[:200])
