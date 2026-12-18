"""
Ilm ja elektri börsihind Eestis.

Andmeallikad:
  1) Open-Meteo Archive API  - tunnine temperatuur ja tuulekiirus
  2) Elering Dashboard API   - Nord Pooli börsihind (Eesti hinnapiirkond)

Andmed ühendatakse tunni (UTC) alusel, analüüsitakse ja visualiseeritakse.

Kasutus:
    python main.py
    python main.py --start 2026-11-01 --end 2026-11-30
    python main.py --lat 58.378 --lon 26.729   # nt Tartu
"""
import argparse
import sys
from datetime import datetime, timedelta, timezone

import matplotlib

matplotlib.use("Agg")  # joonistab faili, ei vaja ekraani
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"
ELERING_URL = "https://dashboard.elering.ee/api/nps/price"
TIMEOUT = 30
LOCAL_TZ = "Europe/Tallinn"


# ----------------------------------------------------------------------------
# 1. Andmete pärimine
# ----------------------------------------------------------------------------
def get_json(url, params):
    """GET-päring koos veakäsitlusega. Tagastab JSON-i või peatab programmi."""
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        sys.exit(f"Viga: päring aegus ({url})")
    except requests.exceptions.HTTPError as e:
        sys.exit(f"Viga: server vastas veaga {e.response.status_code} ({url})\n{e.response.text[:300]}")
    except requests.exceptions.RequestException as e:
        sys.exit(f"Viga: võrguprobleem ({url}): {e}")
    except ValueError:
        sys.exit(f"Viga: vastus ei ole korrektne JSON ({url})")


def fetch_weather(lat, lon, start, end):
    """Open-Meteo: tunnine temperatuur (°C) ja tuulekiirus (m/s), aeg UTC-s."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        "hourly": "temperature_2m,wind_speed_10m",
        "wind_speed_unit": "ms",
        "timezone": "UTC",
    }
    data = get_json(OPEN_METEO_URL, params)
    hourly = data.get("hourly")
    if not hourly or "time" not in hourly:
        sys.exit("Viga: Open-Meteo vastuses puuduvad tunniandmed.")
    df = pd.DataFrame(
        {
            "time_utc": pd.to_datetime(hourly["time"], utc=True),
            "temperature_c": hourly["temperature_2m"],
            "wind_ms": hourly["wind_speed_10m"],
        }
    )
    return df


def fetch_prices(start, end, area="ee"):
    """Elering: börsihind (€/MWh). Päring tehakse UTC ajavahemiku kohta."""
    start_dt = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    end_dt = datetime.fromisoformat(end).replace(tzinfo=timezone.utc) + timedelta(days=1) - timedelta(seconds=1)
    params = {
        "start": start_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "end": end_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
    }
    data = get_json(ELERING_URL, params)
    if not data.get("success"):
        sys.exit("Viga: Elering API ei tagastanud edukat vastust.")
    rows = data.get("data", {}).get(area)
    if not rows:
        sys.exit(f"Viga: Eleringi vastuses puuduvad hinnad piirkonnale '{area}'.")
    df = pd.DataFrame(rows)
    df["time_utc"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
    df = df.rename(columns={"price": "price_eur_mwh"})[["time_utc", "price_eur_mwh"]]
    return df


# ----------------------------------------------------------------------------
# 2. Andmete töötlemine
# ----------------------------------------------------------------------------
def to_hourly(prices):
    """Elering võib anda hindu 15-minutilise sammuga - taandame tunni keskmiseks."""
    prices = prices.dropna(subset=["price_eur_mwh"]).copy()
    prices["time_utc"] = prices["time_utc"].dt.floor("h")
    return prices.groupby("time_utc", as_index=False)["price_eur_mwh"].mean()


def combine(weather, prices):
    """Ühendab allikad tunni (UTC) alusel ja puhastab puuduvad väärtused."""
    weather["time_utc"] = weather["time_utc"].dt.floor("h")
    merged = pd.merge(weather, prices, on="time_utc", how="inner")
    before = len(merged)
    merged = merged.dropna(subset=["temperature_c", "wind_ms", "price_eur_mwh"])
    print(f"Ühendatud ridu: {before}, puuduvate väärtustega eemaldatud: {before - len(merged)}")
    local = merged["time_utc"].dt.tz_convert(LOCAL_TZ)
    merged["datetime_local"] = local.dt.strftime("%Y-%m-%d %H:%M")
    merged["hour_local"] = local.dt.hour
    merged["date_local"] = local.dt.date
    return merged.sort_values("time_utc").reset_index(drop=True)


# ----------------------------------------------------------------------------
# 3. Analüüs (kõik kasutavad korraga ilma- ja hinnaandmeid)
# ----------------------------------------------------------------------------
def analyse(df):
    results = {}

    # 3.1 Keskmine hind nõrga, keskmise ja tugeva tuulega (tertsiilid)
    df["wind_group"] = pd.qcut(df["wind_ms"], 3, labels=["nõrk", "keskmine", "tugev"])
    wind_groups = df.groupby("wind_group", observed=True).agg(
        tuul_keskmine_ms=("wind_ms", "mean"),
        hind_keskmine=("price_eur_mwh", "mean"),
        hind_mediaan=("price_eur_mwh", "median"),
        tunde=("price_eur_mwh", "size"),
    )
    results["wind_groups"] = wind_groups
    weak = wind_groups.loc["nõrk", "hind_keskmine"]
    strong = wind_groups.loc["tugev", "hind_keskmine"]
    results["wind_pct_change"] = (strong - weak) / weak * 100 if weak else float("nan")

    # 3.2 Temperatuur ja hind: külmem vs soojem pool (mediaan)
    median_t = df["temperature_c"].median()
    cold = df[df["temperature_c"] <= median_t]["price_eur_mwh"].mean()
    warm = df[df["temperature_c"] > median_t]["price_eur_mwh"].mean()
    results["temp_median"] = median_t
    results["cold_price"] = cold
    results["warm_price"] = warm

    # 3.3 Korrelatsioonid ja lineaarne regressioon
    results["corr"] = {
        "temp_pearson": df["temperature_c"].corr(df["price_eur_mwh"]),
        "temp_spearman": df["temperature_c"].corr(df["price_eur_mwh"], method="spearman"),
        "wind_pearson": df["wind_ms"].corr(df["price_eur_mwh"]),
        "wind_spearman": df["wind_ms"].corr(df["price_eur_mwh"], method="spearman"),
    }
    slope, intercept = np.polyfit(df["wind_ms"], df["price_eur_mwh"], 1)
    results["wind_fit"] = (slope, intercept)
    results["wind_r2"] = results["corr"]["wind_pearson"] ** 2

    # 3.4 Keskmine hind kellaaja järgi (kohalik aeg)
    by_hour = df.groupby("hour_local")["price_eur_mwh"].mean()
    results["by_hour"] = by_hour
    results["top_hours"] = by_hour.nlargest(3)
    results["low_hours"] = by_hour.nsmallest(3)

    # 3.5 Äärmused
    results["max_row"] = df.loc[df["price_eur_mwh"].idxmax()]
    results["min_row"] = df.loc[df["price_eur_mwh"].idxmin()]

    # 3.6 Hindade kõikuvus tuule gruppide lõikes
    results["wind_std"] = df.groupby("wind_group", observed=True)["price_eur_mwh"].std()
    return results


def print_results(df, r):
    print("\n" + "=" * 60)
    print("ANALÜÜSI TULEMUSED")
    print("=" * 60)
    print(f"Periood: {df['datetime_local'].iloc[0]} .. {df['datetime_local'].iloc[-1]} ({len(df)} tundi)")
    print(f"Keskmine hind: {df['price_eur_mwh'].mean():.1f} €/MWh, "
          f"keskmine temperatuur: {df['temperature_c'].mean():.1f} °C, "
          f"keskmine tuul: {df['wind_ms'].mean():.1f} m/s")

    print("\n1) Keskmine hind tuule tugevuse järgi:")
    print(r["wind_groups"].round(1).to_string())
    print(f"   Tugeva tuule tundide keskmine hind erineb nõrga tuule omast {r['wind_pct_change']:+.1f}%")
    print("   Hinna standardhälve gruppides:", r["wind_std"].round(1).to_dict())

    print(f"\n2) Temperatuur (mediaan {r['temp_median']:.1f} °C):")
    print(f"   külmemate tundide keskmine hind: {r['cold_price']:.1f} €/MWh")
    print(f"   soojemate tundide keskmine hind: {r['warm_price']:.1f} €/MWh")

    c = r["corr"]
    print("\n3) Korrelatsioonid hinnaga:")
    print(f"   temperatuur: Pearson {c['temp_pearson']:+.2f}, Spearman {c['temp_spearman']:+.2f}")
    print(f"   tuulekiirus: Pearson {c['wind_pearson']:+.2f}, Spearman {c['wind_spearman']:+.2f}")
    slope, intercept = r["wind_fit"]
    print(f"   regressioon: hind = {slope:.2f} * tuul + {intercept:.1f} (R² = {r['wind_r2']:.2f})")
    print(f"   iga +1 m/s tuult vastab keskmiselt {slope:+.2f} €/MWh hinnamuutusele")

    print("\n4) Kallimad kellaajad (kohalik aeg):")
    for h, p in r["top_hours"].items():
        print(f"   {h:02d}:00  {p:.1f} €/MWh")
    print("   Odavamad kellaajad:")
    for h, p in r["low_hours"].items():
        print(f"   {h:02d}:00  {p:.1f} €/MWh")

    mx, mn = r["max_row"], r["min_row"]
    print(f"\n5) Kõrgeim hind: {mx['price_eur_mwh']:.1f} €/MWh ({mx['datetime_local']}, "
          f"tuul {mx['wind_ms']:.1f} m/s, {mx['temperature_c']:.1f} °C)")
    print(f"   Madalaim hind: {mn['price_eur_mwh']:.1f} €/MWh ({mn['datetime_local']}, "
          f"tuul {mn['wind_ms']:.1f} m/s, {mn['temperature_c']:.1f} °C)")
    print("\nMärkus: statistiline seos ei tähenda automaatselt põhjuslikku seost.")


# ----------------------------------------------------------------------------
# 4. Diagrammid
# ----------------------------------------------------------------------------
def plot_line(df, path):
    """Diagramm 1: hind ja temperatuur ajas (esimesed 14 päeva loetavuse huvides)."""
    t = pd.to_datetime(df["datetime_local"])
    sub = df[t < t.iloc[0] + pd.Timedelta(days=14)]
    ts = pd.to_datetime(sub["datetime_local"])
    fig, ax1 = plt.subplots(figsize=(12, 5))
    ax1.plot(ts, sub["price_eur_mwh"], color="tab:red", linewidth=1.2, label="Elektri hind")
    ax1.set_ylabel("Hind (€/MWh)", color="tab:red")
    ax1.set_xlabel("Kuupäev ja kellaaeg (Eesti aeg)")
    ax2 = ax1.twinx()
    ax2.plot(ts, sub["temperature_c"], color="tab:blue", linewidth=1.2, label="Temperatuur")
    ax2.set_ylabel("Temperatuur (°C)", color="tab:blue")
    ax1.set_title("Elektri börsihind ja õhutemperatuur Tallinnas (esimesed 14 päeva)")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_scatter(df, r, path):
    """Diagramm 2: tuulekiiruse ja hinna hajuvusdiagramm koos trendijoonega."""
    fig, ax = plt.subplots(figsize=(8, 6))
    sc = ax.scatter(df["wind_ms"], df["price_eur_mwh"], c=df["temperature_c"],
                    cmap="coolwarm", alpha=0.6, s=18)
    slope, intercept = r["wind_fit"]
    xs = np.linspace(df["wind_ms"].min(), df["wind_ms"].max(), 100)
    ax.plot(xs, slope * xs + intercept, color="black", linewidth=2,
            label=f"Trend: {slope:+.1f} €/MWh iga m/s kohta (r = {r['corr']['wind_pearson']:+.2f})")
    fig.colorbar(sc, label="Temperatuur (°C)")
    ax.set_xlabel("Tuulekiirus (m/s)")
    ax.set_ylabel("Elektri hind (€/MWh)")
    ax.set_title("Tuulekiirus ja elektri börsihind")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_hours(r, path):
    """Lisadiagramm: keskmine hind kellaaja järgi."""
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(r["by_hour"].index, r["by_hour"].values, color="tab:orange")
    ax.set_xlabel("Kellaaeg (Eesti aeg)")
    ax.set_ylabel("Keskmine hind (€/MWh)")
    ax.set_xticks(range(0, 24))
    ax.set_title("Elektri keskmine börsihind kellaaja järgi")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Ilma ja elektri börsihinna analüüs")
    parser.add_argument("--start", default="2026-11-01", help="algus (YYYY-MM-DD)")
    parser.add_argument("--end", default="2026-11-30", help="lõpp (YYYY-MM-DD)")
    parser.add_argument("--lat", type=float, default=59.437, help="laiuskraad (vaikimisi Tallinn)")
    parser.add_argument("--lon", type=float, default=24.754, help="pikkuskraad (vaikimisi Tallinn)")
    parser.add_argument("--area", default="ee", help="Eleringi hinnapiirkond: ee, lv, lt, fi")
    args = parser.parse_args()

    print(f"Pärin ilmaandmed Open-Meteost ({args.start} .. {args.end}) ...")
    weather = fetch_weather(args.lat, args.lon, args.start, args.end)
    print(f"  saadud {len(weather)} rida")

    print("Pärin elektri hinnad Eleringist ...")
    prices = to_hourly(fetch_prices(args.start, args.end, args.area))
    print(f"  saadud {len(prices)} tunnihinda")

    df = combine(weather, prices)
    if len(df) < 24:
        sys.exit("Viga: ühendatud andmeid on liiga vähe analüüsiks.")

    out_cols = ["datetime_local", "temperature_c", "wind_ms", "price_eur_mwh"]
    df[out_cols].to_csv("data.csv", index=False, encoding="utf-8")
    print("Salvestatud: data.csv")

    results = analyse(df)
    print_results(df, results)

    plot_line(df, "diagram1.png")
    plot_scatter(df, results, "diagram2.png")
    plot_hours(results, "diagram3.png")
    print("\nSalvestatud: diagram1.png, diagram2.png, diagram3.png")


if __name__ == "__main__":
    main()
