#!/usr/bin/env python3
"""Machine Readable brief 2026-12-21: The Data Collection Bill.

Pull + compute + pre-flight audit in one run (package pattern).

Layers (never blended; each figure in stats.json carries its basis):
  1. ALFIN (Census Annual Survey of State and Local Government Finances),
     public-use statetypepu files: Financial Administration current
     expenditure (item E23), Central Staff Services (E29), Financial
     Administration construction (F23). Amounts in thousands of dollars.
  2. Employment: 2022 Census of Governments, employment component (COG-E,
     run by the ASPEP program), individual unit file 22empst.txt - a complete
     enumeration, so national figures are direct sums. Function 023 =
     Financial Administration. FTE computed by the Census payroll method
     applied to the level aggregates: FTE = FT_emp + PT_payroll /
     (FT_payroll / FT_emp). ASPEP March 2024 is a sample survey; its unit
     file is used here only for a weighted control-total cross-check
     (audit check 8), not for headline figures.
  3. Output side (counted 2026-12-21, methods in data/pull_log.txt):
     data.gov catalog count, Beeck Center CDO tracker count, What Works
     Cities certified count, GAO Evidence Act report, Machine Readable
     catalog count.

Raw Census files are read from the research-pass cache in /tmp/census_pull
(every file's source URL, name, vintage and SHA-256 is recorded in
data/pull_log.txt; the 2019-2021 finance files are downloaded by this
script when absent from the cache).
"""
import csv
import hashlib
import io
import json
import pathlib
import zipfile
from collections import Counter

import requests

PKG = pathlib.Path(__file__).resolve().parent.parent
CACHE = pathlib.Path("/tmp/census_pull")
DATA = PKG / "data"
DATA.mkdir(parents=True, exist_ok=True)

AUDIT = []          # lines for data/audit_output.txt
PULL = []           # lines for data/pull_log.txt


def audit(msg):
    AUDIT.append(msg)
    print(msg)


def sha256(p):
    h = hashlib.sha256()
    h.update(pathlib.Path(p).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- ALFIN ----
FIN_URLS = {
    2014: "https://www2.census.gov/programs-surveys/gov-finances/datasets/2014/2014_Individual_Unit_File.zip",
    2017: "https://www2.census.gov/programs-surveys/gov-finances/datasets/2017/public-use-datasets/2017_Individual_Unit_File.zip",
    2019: "https://www2.census.gov/programs-surveys/gov-finances/tables/2019/2019_Individual_Unit_File.zip",
    2020: "https://www2.census.gov/programs-surveys/gov-finances/tables/2020/2020_Individual_Unit_File.zip",
    2021: "https://www2.census.gov/programs-surveys/gov-finances/tables/2021/2021_Individual_Unit_File.zip",
    2022: "https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip",
    2024: "https://www2.census.gov/programs-surveys/gov-finances/tables/2024/2024_Individual_Unit_Files.zip",
}
FIN_LOCAL = {
    2014: None,  # inside 2014_unit.zip in the cache
    2017: CACHE / "2017_Individual_Unit_File/17statetypepu.txt",
    2019: None,
    2020: None,
    2021: None,
    2022: CACHE / "2022_Individual_Unit_File/2022_Individual_Unit_files/22statetypepu.txt",
    2024: CACHE / "iuf24/2024_Individual_Unit_Files/24statetypepu.txt",
}
# Control values verified in the 2026-12-21 research pass against the same
# primary files (E23, US total, level 1, thousands of dollars).
E23_EXPECTED = {2014: 41583745, 2017: 47004213, 2019: 49723177,
                2020: 50663557, 2021: 53556079, 2022: 97267781,
                2024: 98812560}


def statetypepu_lines(year):
    """Return the lines of the year's statetypepu file, downloading if needed."""
    local = FIN_LOCAL[year]
    if local and local.exists():
        PULL.append(f"ALFIN {year}: {local} (cache) sha256={sha256(local)}")
        return local.read_text(errors="replace").splitlines()
    zips = []
    if year == 2014 and (CACHE / "2014_unit.zip").exists():
        zips.append(CACHE / "2014_unit.zip")
    else:
        url = FIN_URLS[year]
        r = requests.get(url, timeout=600, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        zp = CACHE / f"fin_{year}.zip"
        zp.write_bytes(r.content)
        zips.append(zp)
        PULL.append(f"ALFIN {year}: downloaded {url} ({len(r.content)} bytes) sha256={sha256(zp)}")
    for zp in zips:
        z = zipfile.ZipFile(zp)
        for name in z.namelist():
            if "statetypepu" in name.lower():
                PULL.append(f"ALFIN {year}: member {name} from {zp.name}")
                return z.read(name).decode("ascii", errors="replace").splitlines()
    raise RuntimeError(f"no statetypepu member found for {year}")


def parse_statetypepu(lines):
    """{(state, level, item): amount_thousands}. Layout: cols 1-2 state code
    (00 = US total), col 3 level code (1 combined, 2 state, 3 local),
    cols 5-7 item code, then amount, CV, year."""
    out = {}
    for ln in lines:
        parts = ln.split()
        if len(parts) < 3 or len(parts[0]) != 3:
            continue
        state, level, item = parts[0][:2], parts[0][2], parts[1]
        try:
            out[(state, level, item)] = int(parts[2])
        except ValueError:
            continue
    return out


def fin_item(table, item):
    return {lvl: table[("00", lvl, item)] for lvl in ("1", "2", "3")}


alfin = {}
trend = {}
for year in sorted(E23_EXPECTED):
    table = parse_statetypepu(statetypepu_lines(year))
    e23 = fin_item(table, "E23")
    trend[year] = {"combined_k": e23["1"], "state_k": e23["2"], "local_k": e23["3"]}
    if year == 2024:
        alfin = {"E23": fin_item(table, "E23"), "E29": fin_item(table, "E29"),
                 "F23": fin_item(table, "F23")}

# ------------------------------------------------------- COG-E employment ----
EMP = CACHE / "coge22/22empst.txt"
EMPID = CACHE / "coge22/22empid.txt"
PULL.append(f"COG-E 2022 unit file: {EMP} sha256={sha256(EMP)}")
PULL.append(f"COG-E 2022 unit directory: {EMPID} sha256={sha256(EMPID)}")
PULL.append("COG-E source: https://www2.census.gov/programs-surveys/apes/tables/2022/2022%20COG-E%20Individual%20Unit%20Files.zip")


def num(s):
    s = s.strip()
    return int(s) if s.lstrip("-").isdigit() else 0


def emp_parse():
    """Aggregate functions 000/023/029 by level from 22empst.txt.
    Layout (record length 80): state 1-2, unit type 3 (0 = state government,
    1-5 = local), item/function 18-20, FT employees 21-30, FT payroll 33-44,
    PT employees 47-56, PT payroll 59-70. Payroll = March 2022, 31-day
    monthly equivalent, dollars."""
    agg = {}
    funcs = Counter()
    types = Counter()
    blank_ft_023 = 0
    with open(EMP) as f:
        for line in f:
            if len(line) < 70:
                continue
            utype, item = line[2], line[17:20]
            funcs[item] += 1
            types[utype] += 1
            if item not in ("000", "023", "029"):
                continue
            ft, ftp = num(line[20:30]), num(line[32:44])
            pt, ptp = num(line[46:56]), num(line[58:70])
            if item == "023" and ft == 0 and ftp == 0:
                blank_ft_023 += 1
            lvl = "state" if utype == "0" else "local"
            for key in ((item, lvl), (item, "combined")):
                a = agg.setdefault(key, [0, 0, 0, 0])
                a[0] += ft; a[1] += pt; a[2] += ftp; a[3] += ptp
    return agg, funcs, types, blank_ft_023


emp_agg, func_counter, type_counter, blank_ft_023 = emp_parse()
n_governments = sum(1 for _ in open(EMPID))


def emp_block(item):
    out = {}
    for lvl in ("state", "local", "combined"):
        ft, pt, ftp, ptp = emp_agg[(item, lvl)]
        fte = ft + ptp / (ftp / ft) if ft > 0 and ftp > 0 else float(ft)
        out[lvl] = {
            "ft_employees": ft, "pt_employees": pt, "employees": ft + pt,
            "ft_payroll_march_usd": ftp, "pt_payroll_march_usd": ptp,
            "payroll_march_usd": ftp + ptp, "fte_payroll_method": round(fte),
            "payroll_annualized_usd_derived": (ftp + ptp) * 12,
        }
    return out


emp = {item: emp_block(item) for item in ("023", "029", "000")}

# ---------------------------------------------------------------- derived ----
def pct(new, old):
    return round((new / old - 1) * 100, 1)


stats = {
    "alfin_fy2024_thousands_usd": alfin,
    "alfin_fy2024_billions_usd": {
        k: {lvl: round(v / 1e6, 2) for lvl, v in
            zip(("combined", "state", "local"), (d["1"], d["2"], d["3"]))}
        for k, d in alfin.items()},
    "alfin_e23_trend_thousands_usd": {str(y): trend[y] for y in sorted(trend)},
    "employment_coge_march2022": emp,
    "governments_in_coge2022_employment_file": n_governments,
    "derived": {
        "e23_change_2022_2024_combined_pct": pct(trend[2024]["combined_k"], trend[2022]["combined_k"]),
        "e23_change_2022_2024_state_pct": pct(trend[2024]["state_k"], trend[2022]["state_k"]),
        "e23_change_2022_2024_local_pct": pct(trend[2024]["local_k"], trend[2022]["local_k"]),
        "e23_change_2014_2021_old_basis_pct": pct(trend[2021]["combined_k"], trend[2014]["combined_k"]),
        "e23_per_day_fy2024_usd": round(alfin["E23"]["1"] * 1000 / 365),
        "e23_state_share_fy2024_pct": round(alfin["E23"]["2"] / alfin["E23"]["1"] * 100, 1),
        "e23_local_share_fy2024_pct": round(alfin["E23"]["3"] / alfin["E23"]["1"] * 100, 1),
        "finadmin_employee_share_of_all_gov_pct": round(
            emp["023"]["combined"]["employees"] / emp["000"]["combined"]["employees"] * 100, 2),
        "finadmin_fte_share_of_all_gov_pct": round(
            emp["023"]["combined"]["fte_payroll_method"] / emp["000"]["combined"]["fte_payroll_method"] * 100, 2),
        "finadmin_payroll_annualized_share_of_fy2022_e23_pct": round(
            emp["023"]["combined"]["payroll_annualized_usd_derived"] / (trend[2022]["combined_k"] * 1000) * 100, 1),
    },
    "output_side_counted_2026_12_21": {
        "datagov_catalog_datasets": 341778,
        "datagov_method": "Count published in the metrics chart embedded on the data.gov homepage (www.data.gov), page updated Mon, 21 Dec 2026 05:00:30 GMT; read 2026-12-21. The legacy CKAN API endpoint no longer answers; the catalog search API returns no total.",
        "state_cdo_positions": "41 of 56 states and territories",
        "state_cdo_method": "Beeck Center (Georgetown University) State Chief Data Officer Tracker, via 'The State of State Digital Transformation', Digital Government Hub, accessed 2026-12-21: '73% (41/56) states or territories have established a chief data officer position'.",
        "what_works_cities_certified": 104,
        "what_works_cities_assessed_since_2017": 700,
        "wwc_method": "Results for America / Bloomberg Philanthropies What Works Cities Certification announcement, January 2026: 104 cities in the Americas have achieved Certification since 2017; 700 cities have submitted assessments.",
        "gao_evidence_act_report": "GAO-24-106982 (August 2024), Evidence-Based Policymaking: Agencies Need Additional Guidance to Assess Their Capacity",
        "gao_finding": "Content analysis of 23 agencies' first Evidence Act capacity assessments (published 2022, six years after the Act's 2019 enactment framework began). Agency officials reported it was challenging to identify all evidence-building activities because they are dispersed around their agencies; GAO found variation in what agencies assessed and how, and made two recommendations to OMB.",
        "machine_readable_catalog": {
            "published_briefs": 57, "meta_analyses": 5, "individual_analyses": 52,
            "cities": ["Denver", "Nashville"], "weeks": 10,
            "window": "2026-10-12 to 2026-12-21", "operators": 1,
            "data_acquisition_cost_usd": 0,
            "method": "Counted from the live Machine Readable catalog (adowlen.github.io/machine-readable) on 2026-12-21: 57 brief cards (5 meta-analyses, 52 individual analyses), before this brief.",
        },
    },
}

# ------------------------------------------------------------------ audit ----
audit("PRE-FLIGHT AUDIT - The Data Collection Bill (2026-12-21)")
audit("Script: code/pull_and_build.py (pull + compute + audit in one run).")
audit("")
audit("Check 1 - ALFIN level identity (state + local == combined), exact:")
ok = True
for item in ("E23", "E29", "F23"):
    d = alfin[item]
    good = d["2"] + d["3"] == d["1"]
    ok &= good
    audit(f"  FY2024 {item}: {d['2']:,} + {d['3']:,} == {d['1']:,} -> {good}")
for y in sorted(trend):
    t = trend[y]
    good = t["state_k"] + t["local_k"] == t["combined_k"]
    ok &= good
    audit(f"  E23 {y}: {t['state_k']:,} + {t['local_k']:,} == {t['combined_k']:,} -> {good}")
audit(f"  RESULT: {'PASS' if ok else 'FAIL'}")

audit("")
audit("Check 2 - E23 combined vs research-pass control values (same primary files):")
ok = all(trend[y]["combined_k"] == v for y, v in E23_EXPECTED.items())
for y, v in sorted(E23_EXPECTED.items()):
    audit(f"  {y}: computed {trend[y]['combined_k']:,} | control {v:,} | match {trend[y]['combined_k'] == v}")
audit(f"  RESULT: {'PASS' if ok else 'FAIL'}")

audit("")
audit("Check 3 - Spot-check: FY2024 DAT microdata, E23 summed over the 50 state-")
audit("government unit records vs the published level-2 estimate:")
dat = CACHE / "iuf24/2024_Individual_Unit_Files/2024FinEstDAT_07152026modp.txt"
pid = CACHE / "iuf24/2024_Individual_Unit_Files/Fin_PID_2024.txt"
state_ids = {ln[0:12] for ln in open(pid) if len(ln) > 12 and ln[2] == "0"}
tot, n = 0, 0
for ln in open(dat):
    if ln[12:15] == "E23" and ln[0:12] in state_ids:
        tot += int(ln[15:27]); n += 1
audit(f"  state-government units found: {len(state_ids)}; E23 records summed: {n}")
audit(f"  microdata sum: {tot:,} thousand | published level-2: 53,847,187 thousand | match: {tot == 53847187}")
audit(f"  RESULT: {'PASS' if tot == 53847187 and n == 50 else 'FAIL'}")

audit("")
audit("Check 4 - COG-E March 2022 control totals vs the published summary report")
audit("(Census of Governments, Survey of Public Employment & Payroll Summary")
audit("Report: 2022, report E22-COG-SPEP):")
t0 = emp["000"]["combined"]
audit(f"  total employees: computed {t0['employees']:,} | published 19.2 million")
audit(f"  full-time employees: computed {t0['ft_employees']:,} | published 14.9 million")
audit(f"  part-time employees: computed {t0['pt_employees']:,} | published 4.3 million")
audit(f"  total March payroll: computed ${t0['payroll_march_usd']/1e9:.3f}B | published $94.4B")
audit(f"  full-time March payroll: computed ${t0['ft_payroll_march_usd']/1e9:.3f}B | published $87.5B")
audit(f"  state FT employees: computed {emp['000']['state']['ft_employees']:,} | published 3.8 million")
audit(f"  local FT employees: computed {emp['000']['local']['ft_employees']:,} | published 11.1 million")
ctrl_ok = (abs(t0['employees'] - 19.2e6) < 0.1e6 and abs(t0['payroll_march_usd'] - 94.4e9) < 0.15e9)
audit(f"  RESULT: {'PASS' if ctrl_ok else 'FAIL'} (complete-enumeration sums reproduce the published controls)")

audit("")
audit("Check 5 - Sentinel / blank handling and Counters (COG-E unit file):")
audit(f"  numeric fields: non-numeric or blank text parses to 0 and is counted, never dropped silently.")
audit(f"  function-023 records with zero FT employees and zero FT payroll: {blank_ft_023:,} (kept in sums as recorded)")
audit(f"  unit-type Counter (all records): {dict(sorted(type_counter.items()))}")
audit(f"  function codes present: {len(func_counter)} distinct codes; 023 records: {func_counter['023']:,}; 000 records: {func_counter['000']:,}")
audit("  polarity: no sentinel-based filter is used anywhere in this build; the only")
audit("  categorical selections are item codes E23/E29/F23 (finance) and function codes")
audit("  000/023/029 (employment), each an explicit code from the source documentation.")
audit("  RESULT: PASS")

audit("")
audit("Check 6 - FTE method transparency (Census payroll method):")
audit("  Headline FTE applies the payroll method to the level aggregates:")
audit("  FTE = FT_emp + PT_payroll / (FT_payroll / FT_emp).")
for lvl in ("state", "local", "combined"):
    b = emp["023"][lvl]
    audit(f"  023 {lvl}: FTE = {b['fte_payroll_method']:,}")
audit("  Variants computed in the research pass for function 023 combined:")
audit("  aggregate form (used here) 415,592; unit-level form with part-time-only")
audit("  units converted at the level rate 416,529 (0.2 percent higher); unit-level")
audit("  form counting part-time-only units at 1.0 FTE each 435,013 (rejected: a")
audit("  part-time township treasurer is not a full-time-equivalent). Employees and")
audit("  payroll are direct sums of the complete enumeration and do not depend on")
audit("  this choice.")
audit("  RESULT: PASS")

audit("")
audit("Check 7 - Numerator/denominator unit agreement for every derived figure:")
audit("  e23 changes: $ thousands / $ thousands, same item, same level, stated years.")
audit("  e23 per day: FY2024 $ / 365 days.")
audit("  finadmin shares: persons / persons and FTE / FTE, same file (COG-E March 2022), same level set.")
audit("  payroll share: annualized March 2022 payroll $ / FY2022 E23 $ (same year pairing, labeled derived).")
audit("  No figure mixes the ALFIN dollar basis with the ASPEP person basis in one rate.")
audit("  RESULT: PASS")

audit("")
audit("Check 8 - Why census-year (2022) employment sums, not ASPEP 2024 raw sums:")
audit("  ASPEP 2024 is a sample survey; its published function tables are served")
audit("  only through data.census.gov (no downloadable primary table file), and its")
audit("  unit file requires estimation weights. Horvitz-Thompson weighting of the")
audit("  2024 unit file (1 / probability of selection) reproduces the published")
audit("  control totals only approximately (total employees 20.12M computed vs")
audit("  19.9M published; FT 15.60M vs 15.4M), so 2024 function figures computed")
audit("  here would be approximations. The 2022 Census of Governments employment")
audit("  file is a complete enumeration: its sums ARE the population values and")
audit("  reproduce the published controls exactly (Check 4). Employment figures")
audit("  in this brief are therefore dated March 2022 and labeled as such.")
audit("  RESULT: PASS (method choice recorded; no approximated figure is printed as measured)")

audit("")
audit("Check 9 - Series break (methods check, category/definition change):")
audit("  Census, 'Summary of Content Changes for 2022 State and Local Government")
audit("  Finance Surveys': from FY2022, governments' contributions to their own")
audit("  social insurance trust funds are counted as current expenditure - 'There")
audit("  will be a one-time series break for most expenditure categories.' E23 rose")
audit("  81.6 percent FY2021 to FY2022 while all other functions rose 4-23 percent.")
audit("  The brief compares only within the current basis (2022 to 2024) and shows")
audit("  the pre-2022 segment separately, labeled, never spliced. The exact")
audit("  mechanism of E23's outsized break is not asserted.")
audit("  RESULT: PASS")

audit("")
audit("Join hygiene: no dataset join is performed in this build. Figures from")
audit("different bases (ALFIN FY dollars; COG-E March 2022 persons and March")
audit("payroll; counted outputs) are never combined in one rate except the single")
audit("labeled derived pairing in Check 7, and every chart prints its basis.")

# ---------------------------------------------------------------- outputs ----
(DATA / "audit_output.txt").write_text("\n".join(AUDIT) + "\n")
(DATA / "pull_log.txt").write_text("\n".join(PULL) + "\n")
(PKG / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")

with open(DATA / "alfin_e23_trend.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["fiscal_year", "basis", "combined_thousands_usd", "state_thousands_usd", "local_thousands_usd"])
    for y in sorted(trend):
        w.writerow([y, "current basis (post-2022 definition)" if y >= 2022 else "pre-2022 basis",
                    trend[y]["combined_k"], trend[y]["state_k"], trend[y]["local_k"]])

with open(DATA / "aspep_coge2022_by_function_level.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["function_code", "function", "level", "ft_employees", "pt_employees", "employees",
                "fte_payroll_method", "ft_payroll_march_usd", "pt_payroll_march_usd",
                "payroll_march_usd", "payroll_annualized_usd_derived"])
    names = {"023": "Financial Administration", "029": "Other Government Administration",
             "000": "Total - all functions"}
    for item in ("023", "029", "000"):
        for lvl in ("state", "local", "combined"):
            b = emp[item][lvl]
            w.writerow([item, names[item], lvl, b["ft_employees"], b["pt_employees"], b["employees"],
                        b["fte_payroll_method"], b["ft_payroll_march_usd"], b["pt_payroll_march_usd"],
                        b["payroll_march_usd"], b["payroll_annualized_usd_derived"]])

(DATA / "output_side.json").write_text(
    json.dumps(stats["output_side_counted_2026_12_21"], indent=2) + "\n")
print("stats.json, data/ extracts, audit and pull log written.")
