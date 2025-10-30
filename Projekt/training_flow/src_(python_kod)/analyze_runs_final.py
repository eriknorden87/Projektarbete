import os
import glob
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import requests
import json
import time

# === INPUT/OUTPUT paths ===
file_path = r"C:\Projekt\training_flow\data_(träningsdata CSV)\runs_jul_aug_2025.csv"
output_dir = r"C:\Projekt\training_flow\output"
os.makedirs(output_dir, exist_ok=True)

if not os.path.exists(file_path):
    raise FileNotFoundError(f"Filen hittades inte: {file_path}")

# === LÄS CSV OCH RENSA KOLUMNNAMN ===
df = pd.read_csv(file_path)
df.columns = df.columns.str.strip()
print("Kolumner i CSV efter strip:", df.columns.tolist())

required = ["datum", "distans_km", "tidsminuter", "klockslag", "puls_bpm", "somn_timmar"]
missing = [c for c in required if c not in df.columns]
if missing:
    raise ValueError(f"Saknade kolumner: {missing}")

df["datum"] = pd.to_datetime(df["datum"], errors="coerce")
for col in ["distans_km", "tidsminuter", "puls_bpm", "somn_timmar"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["datum", "distans_km", "tidsminuter", "puls_bpm", "somn_timmar"])
df = df[(df["distans_km"] > 0) & (df["tidsminuter"] > 0)]
df = df.sort_values("datum").reset_index(drop=True)
df["tempo_min_per_km"] = df["tidsminuter"] / df["distans_km"]

# === KATEGORISERA TID ===
def kategorisera_tid(klockslag: str) -> str:
    try:
        hour = int(str(klockslag).split(":")[0])
    except:
        return "Övrigt"
    if 5 <= hour < 11:
        return "Morgon"
    elif 11 <= hour < 14:
        return "Lunch"
    elif 14 <= hour < 23:
        return "Kväll"
    else:
        return "Övrigt"

df["tid_på_dagen"] = df["klockslag"].str.strip().apply(kategorisera_tid)
kategori_ordning = ["Morgon", "Lunch", "Kväll", "Övrigt"]
df["tid_på_dagen"] = pd.Categorical(df["tid_på_dagen"], categories=kategori_ordning, ordered=True)

# === WEATHER API (cache) ===
API_KEY = "L642VHXJRBKJ5CW29M85VRK9X"
STAD = "Barcelona,ES"
CACHE_DIR = os.path.join(output_dir, "weather_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

def get_temperature_from_cache(cache, date, time_str):
    year, month = date.year, date.month
    data = cache.get((year, month))
    if not data:
        return None
    day_data = next((d for d in data["days"] if d["datetime"] == date.strftime("%Y-%m-%d")), None)
    if not day_data:
        return None
    hh = time_str.strip()[:2]
    hour_data = next((h for h in day_data["hours"] if h["datetime"].startswith(hh)), None)
    if not hour_data:
        return None
    return hour_data.get("temp")

wanted_months = [(2025, 7), (2025, 8)]
cache = {}
for year, month in wanted_months:
    cache_file = os.path.join(CACHE_DIR, f"{year}-{month:02d}.json")
    if os.path.exists(cache_file):
        with open(cache_file, "r", encoding="utf-8") as f:
            cache[(year, month)] = json.load(f)
        print(f"✅ Använder cache för {year}-{month:02d}")
    else:
        print(f"⚠️ Ingen cache för {year}-{month:02d}, hoppar över hämtning för att undvika rate-limit")

def safe_get_temp(row):
    temp = get_temperature_from_cache(cache, row["datum"], row["klockslag"])
    return temp if temp is not None else np.nan

df["temperatur_C"] = df.apply(safe_get_temp, axis=1)

# === BERÄKNA DAGAR SEDAN VILA ===
full_dates = pd.date_range(df["datum"].min(), df["datum"].max())
all_days = pd.DataFrame({"datum": full_dates})
all_days["träning"] = all_days["datum"].isin(df["datum"])

dagar = []
days_since_rest = 0
for has_training in all_days["träning"]:
    if not has_training:
        days_since_rest = 0
    else:
        days_since_rest += 1
    dagar.append(days_since_rest)

all_days["dagar_sedan_vila"] = dagar
df = df.merge(all_days[["datum", "dagar_sedan_vila"]], on="datum", how="left")

# === OUTPUT: Rensa tidigare filer ===
for f in glob.glob(os.path.join(output_dir, "*")):
    if os.path.isfile(f):
        os.remove(f)
print(f"Rensade tidigare filer i: {output_dir}")

# === ANALYS PER TID PÅ DAGEN ===
grp = df.groupby("tid_på_dagen", observed=True).agg(
    snittempo=("tempo_min_per_km", "mean"),
    antal_pass=("tempo_min_per_km", "count"),
    snittpuls=("puls_bpm", "mean"),
    snittemp=("temperatur_C", "mean"),
    snabbaste_tempo=("tempo_min_per_km", "min"),
).reset_index()
grp.to_csv(os.path.join(output_dir, "summary_tid.csv"), index=False)

# === SNABBASTE PASS ===
best_idx = df["tempo_min_per_km"].idxmin()
best_row = df.loc[best_idx]
print("Snabbaste passet:", best_row.to_dict())

# === KORRELATIONER ===
corr_puls = df["puls_bpm"].corr(df["tempo_min_per_km"])
corr_temp = df["temperatur_C"].corr(df["tempo_min_per_km"])
corr_somn = df["somn_timmar"].corr(df["tempo_min_per_km"])

corr_df = pd.DataFrame({
    "Variabel": ["Puls", "Temperatur", "Sömn"],
    "Korrelationskoefficient": [corr_puls, corr_temp, corr_somn]
})
print("\n=== Korrelationer mot tempo (min/km) ===")
print(corr_df.to_string(index=False, float_format="%.3f"))

# === ANALYS: TEMPO VS DAGAR SEDAN VILA ===
vila_grp = (
    df.groupby("dagar_sedan_vila", observed=True)
      .agg(
          snittempo=("tempo_min_per_km", "mean"),
          snittpuls=("puls_bpm", "mean"),
          antal_pass=("tempo_min_per_km", "count")
      )
      .reset_index()
      .sort_values("dagar_sedan_vila")
)
vila_grp.to_csv(os.path.join(output_dir, "summary_vila.csv"), index=False)
print("\n=== Tempo beroende på antal dagar sedan vila ===")
print(vila_grp.to_string(index=False, float_format="%.2f"))

# === AUTOMATISK TOLKNING ===
if len(vila_grp) > 1:
    best_row = vila_grp.loc[vila_grp["snittempo"].idxmin()]
    worst_row = vila_grp.loc[vila_grp["snittempo"].idxmax()]
    diff_pct = ((worst_row["snittempo"] - best_row["snittempo"]) / best_row["snittempo"]) * 100
    analysis_text = (
        f"🏁 Du presterar bäst efter {int(best_row['dagar_sedan_vila'])} dagars vila "
        f"(snittempo {best_row['snittempo']:.2f} min/km).\n"
        f"Vid {int(worst_row['dagar_sedan_vila'])} dagars träning utan paus försämras tempot med {diff_pct:.1f}%.\n"
        f"Totalt {len(df)} pass analyserade."
    )
    print("\n" + analysis_text)

    with open(os.path.join(output_dir, "vilodags_analys.txt"), "w", encoding="utf-8") as f:
        f.write(analysis_text)

# === GRAF: TEMPO + DAGAR SEDAN VILA ===
plt.figure(figsize=(8,5))
ax1 = plt.gca()
ax2 = ax1.twinx()
ax1.plot(df["datum"], df["tempo_min_per_km"], color="blue", marker="o", label="Tempo (min/km)")
ax2.plot(df["datum"], df["dagar_sedan_vila"], color="red", linestyle="--", marker="x", label="Dagar sedan vila")
ax1.set_xlabel("Datum")
ax1.set_ylabel("Tempo (min/km)", color="blue")
ax2.set_ylabel("Dagar sedan vila", color="red")
plt.title("Tempo och antal dagar sedan vila")
lines, labels = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines + lines2, labels + labels2, loc="upper right")
plt.gcf().autofmt_xdate()
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "tempo_vs_vila.png"))
plt.close()

# === GRAF: SNITTEMPO VS ANTAL DAGAR SEDAN VILA ===
plt.figure(figsize=(6,4))
plt.bar(vila_grp["dagar_sedan_vila"], vila_grp["snittempo"], color="steelblue")
plt.xlabel("Dagar sedan vila")
plt.ylabel("Snittempo (min/km)")
plt.title("Snittempo beroende på antal dagar sedan vila")
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "tempo_vs_vilodagar.png"))
plt.close()

# === ÖVRIGA GRAFER ===
temp_df = df.dropna(subset=["temperatur_C", "tempo_min_per_km"])
if len(temp_df) > 1:
    m, b = np.polyfit(temp_df["temperatur_C"], temp_df["tempo_min_per_km"], 1)
    plt.figure(figsize=(6,4))
    plt.scatter(temp_df["temperatur_C"], temp_df["tempo_min_per_km"], alpha=0.7, color="green")
    plt.xlabel("Temperatur (°C)")
    plt.ylabel("Tempo (min/km)")
    plt.title("Tempo vs Temperatur")
    plt.plot(temp_df["temperatur_C"], m*temp_df["temperatur_C"] + b, color="red", linestyle="--",
             label=f"Trend: y={m:.2f}x+{b:.2f}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "tempo_vs_temp.png"))
    plt.close()

somn_df = df.dropna(subset=["somn_timmar", "tempo_min_per_km"])
if len(somn_df) > 1:
    m, b = np.polyfit(somn_df["somn_timmar"], somn_df["tempo_min_per_km"], 1)
    plt.figure(figsize=(6,4))
    plt.scatter(somn_df["somn_timmar"], somn_df["tempo_min_per_km"], alpha=0.7, color="purple")
    plt.xlabel("Sömn (timmar)")
    plt.ylabel("Tempo (min/km)")
    plt.title("Tempo vs Sömn")
    plt.plot(somn_df["somn_timmar"], m*somn_df["somn_timmar"] + b, color="red", linestyle="--",
             label=f"Trend: y={m:.2f}x+{b:.2f}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "tempo_vs_somn.png"))
    plt.close()

plt.figure()
plt.plot(df["datum"], df["distans_km"], marker="o", linestyle="-", color="blue")
plt.xlabel("Datum")
plt.ylabel("Distans (km)")
plt.title("Distans över tid")
plt.gcf().autofmt_xdate()
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "distans_graf.png"))
plt.close()

grp_sorted = grp.sort_values("tid_på_dagen")
plt.figure()
plt.bar(grp_sorted["tid_på_dagen"], grp_sorted["snittempo"], color="skyblue")
plt.ylabel("Tempo (min/km)")
plt.xlabel("Tid på dagen")
plt.title("Snittempo per tid på dagen")
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "tempo_tid.png"))
plt.close()

pulse_df = df.dropna(subset=["tempo_min_per_km", "puls_bpm"])
if len(pulse_df) > 1:
    m, b = np.polyfit(pulse_df["tempo_min_per_km"], pulse_df["puls_bpm"], 1)
    plt.figure()
    plt.scatter(df["tempo_min_per_km"], df["puls_bpm"], alpha=0.7, color="orange", label="Pass")
    plt.plot(pulse_df["tempo_min_per_km"], m*pulse_df["tempo_min_per_km"] + b, color="red", linestyle="--", label="Trendlinje")
    plt.xlabel("Tempo (min/km)")
    plt.ylabel("Puls (bpm)")
    plt.title("Tempo vs Puls")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "tempo_vs_puls.png"))
    plt.close()

print("\nAnalys färdig ✅ Filer sparade i:", output_dir)
