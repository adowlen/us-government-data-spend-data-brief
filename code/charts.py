import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
PKG = pathlib.Path(__file__).resolve().parent.parent
s = json.loads((PKG / "stats.json").read_text())
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.facecolor": "#222222",
                     "figure.facecolor": "#222222", "savefig.facecolor": "#222222",
                     "text.color": "white", "axes.labelcolor": "white",
                     "xtick.color": "white", "ytick.color": "white",
                     "axes.edgecolor": "#888888"})
AMBER = "#E8A317"; TEAL = "#2A9D8F"; GRAY = "#9A9A9A"

# Chart 1 - FY2024 spend layers. One basis only: ALFIN FY2024 dollars.
b = s["alfin_fy2024_billions_usd"]
labels = ["Financial Administration\nconstruction (F23), combined",
          "Central Staff Services (E29)\nlocal governments",
          "Central Staff Services (E29)\nstate governments",
          "Financial Administration (E23)\nlocal governments",
          "Financial Administration (E23)\nstate governments"]
vals = [b["F23"]["combined"], b["E29"]["local"], b["E29"]["state"],
        b["E23"]["local"], b["E23"]["state"]]
colors = [GRAY, TEAL, TEAL, AMBER, AMBER]
fig, ax = plt.subplots(figsize=(8.6, 4.6))
bars = ax.barh(labels, vals, color=colors)
for bar, v in zip(bars, vals):
    ax.text(v + 1.2, bar.get_y() + bar.get_height() / 2, f"${v:.2f}B",
            va="center", fontsize=10)
ax.set_xlabel("Billions of dollars, fiscal year 2024")
ax.set_title("Running the collection-and-administration machine, FY2024\n"
             "Basis: U.S. Census Bureau ALFIN FY2024, current basis; current operation\n"
             "except F23 (construction). E23 combined \$98.81B; E29 combined \$49.98B.",
             fontsize=11)
ax.set_xlim(0, 62)
plt.tight_layout(); plt.savefig(PKG / "charts/chart_spend_fy2024.png", dpi=200); plt.close()

# Chart 2 - E23 trend with the FY2022 series break. Two labeled segments,
# never spliced: no line crosses the break.
t = s["alfin_e23_trend_thousands_usd"]
old_x = [2014, 2017, 2019, 2020, 2021]
old_y = [t[str(y)]["combined_k"] / 1e6 for y in old_x]
new_x = [2022, 2024]
new_y = [t[str(y)]["combined_k"] / 1e6 for y in new_x]
fig, ax = plt.subplots(figsize=(8.6, 4.6))
ax.plot(old_x, old_y, "o-", color=GRAY, lw=2, ms=6, label="Pre-2022 basis")
ax.plot(new_x, new_y, "o-", color=AMBER, lw=2.5, ms=7, label="Current basis (FY2022 on)")
for x, y in zip(old_x, old_y):
    ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 9),
                ha="center", fontsize=9, color=GRAY)
for x, y in zip(new_x, new_y):
    ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 10),
                ha="center", fontsize=10, color=AMBER)
ax.axvline(2021.5, color="white", ls="--", lw=1)
ax.text(2021.42, 108, "SERIES BREAK, FY2022", ha="right", fontsize=9.5, color="white")
ax.set_ylabel("Financial Administration current expenditure, $ billions")
ax.set_title("Financial Administration spending, FY2014-FY2024 - two bases, not one trend\n"
             "Basis: Census ALFIN item E23, state + local combined. From FY2022, Census counts\n"
             "governments' contributions to their own social insurance trust funds as current\n"
             "expenditure (one-time series break, per Census). Segments are not comparable\n"
             "across the break; on the current basis, FY2022 to FY2024 is +1.6% (derived).",
             fontsize=10.5)
ax.set_ylim(30, 118); ax.set_xlim(2013, 2025)
ax.legend(loc="lower right", fontsize=9, frameon=False)
plt.tight_layout(); plt.savefig(PKG / "charts/chart_trend_break.png", dpi=200); plt.close()

# Chart 3 - Workforce, March 2022. One basis only: COG-E persons / FTE.
e = s["employment_coge_march2022"]["023"]
cats = ["State governments", "Local governments"]
emps = [e["state"]["employees"], e["local"]["employees"]]
ftes = [e["state"]["fte_payroll_method"], e["local"]["fte_payroll_method"]]
import numpy as np
x = np.arange(len(cats)); w = 0.38
fig, ax = plt.subplots(figsize=(8.6, 4.6))
b1 = ax.bar(x - w / 2, emps, w, color=AMBER, label="Employees (persons)")
b2 = ax.bar(x + w / 2, ftes, w, color=TEAL, label="Full-time-equivalent (payroll method)")
for bars in (b1, b2):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 7000,
                f"{int(bar.get_height()):,}", ha="center", fontsize=10)
ax.set_xticks(x); ax.set_xticklabels(cats)
ax.set_ylabel("People, March 2022")
ax.set_title("The Financial Administration workforce: 453,764 employees, 415,592 FTE\n"
             "Basis: 2022 Census of Governments employment file (complete enumeration),\n"
             "function Financial Administration, March 2022. March payroll \$2.50B combined\n"
             "(state \$1.01B, local \$1.49B). FTE computed by the Census payroll method.",
             fontsize=10.5)
ax.set_ylim(0, 320000)
ax.legend(loc="upper left", fontsize=9, frameon=False)
plt.tight_layout(); plt.savefig(PKG / "charts/chart_workforce_2022.png", dpi=200); plt.close()
print("charts done")
