import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"


def work_formats(v):
    out = []
    for block in (v.get("workFormats") or []):
        out += block.get("workFormatsElement", [])
    return ",".join(out)


def role_ids(v):
    out = []
    for block in (v.get("professionalRoleIds") or []):
        out += block.get("professionalRoleId", [])
    return ",".join(str(x) for x in out)


def work_schedule(v):
    out = []
    for block in (v.get("workScheduleByDays") or []):
        out += block.get("workScheduleByDaysElement", [])
    return ",".join(out)


def working_hours(v):
    out = []
    for block in (v.get("workingHours") or []):
        out += block.get("workingHoursElement", [])
    return ",".join(out)


def civil_law_contracts(v):
    out = []
    for block in (v.get("civilLawContracts") or []):
        out += block.get("civilLawContractsElement", [])
    return ",".join(out)


def languages(v):
    out = []
    for block in (v.get("languages") or []):
        for lang in block.get("language", []):
            out.append(f"{lang.get('isoCode')}:{lang.get('degree')}")
    return ",".join(out)


def combine():
    rows = []
    for f in glob.glob(str(DATA_RAW / "role-*.json")):
        try:
            vacancies = json.loads(open(f, encoding="utf-8").read())
        except Exception:
            continue
        collected_area_id = int(f.split("_area-")[1].split("_")[0])
        for v in vacancies:
            c = v.get("compensation") or {}
            area = v.get("area") or {}
            address = v.get("address") or {}
            pub = v.get("publicationTime") or {}
            rows.append({
                "vacancy_id": v.get("vacancyId"),
                "name": v.get("name"),
                "collected_area_id": collected_area_id,
                "area_id": area.get("@id"),
                "area_name": area.get("name"),
                "address_city": address.get("city"),
                "address_display": address.get("displayName"),
                "salary_from": c.get("from"),
                "salary_to": c.get("to"),
                "currency": c.get("currencyCode"),
                "gross": c.get("gross"),
                "salary_mode": c.get("mode"),
                "experience_code": v.get("workExperience"),
                "employment": (v.get("employment") or {}).get("@type"),
                "employment_form": v.get("employmentForm"),
                "work_formats": work_formats(v),
                "work_schedule": work_schedule(v),
                "working_hours": working_hours(v),
                "role_ids": role_ids(v),
                "company": (v.get("company") or {}).get("name"),
                "responses_count": v.get("responsesCount"),
                "total_responses_count": v.get("totalResponsesCount"),
                "internship": v.get("internship"),
                "night_shifts": v.get("nightShifts"),
                "accept_temporary": v.get("acceptTemporary"),
                "accept_labor_contract": v.get("acceptLaborContract"),
                "response_letter_required": v.get("@responseLetterRequired"),
                "civil_law_contracts": civil_law_contracts(v),
                "languages": languages(v),
                "publication_time": pub.get("$"),
            })

    df = pd.DataFrame(rows)
    DATA_INTERIM.mkdir(parents=True, exist_ok=True)
    out = DATA_INTERIM / "vacancies_raw.csv"
    df.to_csv(out, index=False)
    print(f"combined {len(df)} vacancies from raw files")
    print(f"saved: {out}")
    return df


if __name__ == "__main__":
    combine()
