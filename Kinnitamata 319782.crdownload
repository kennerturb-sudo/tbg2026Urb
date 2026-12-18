"""
Andmeanalüüs avalike API-de põhjal
Teema: kuidas on ilmastikutingimused seotud elektri börsihinnaga Eestis?

API 1: Open-Meteo (ajalooline ilm Tallinnas: temperatuur, tuulekiirus)
API 2: Elering (Nord Pool börsihind Eesti hinnapiirkonnas)

Andmed ühendatakse kuupäeva ja kellaaja (tunni) alusel.

Kasutamine:
    python main.py                                  # viimased 30 päeva
    python main.py --start 2026-11-01 --end 2026-11-30
"""

import argparse
import sys
from datetime import date, datetime, timedelta, timezone

import matplotlib

matplotlib.use("Agg")  # diagrammid salvestatakse faili, aknaid ei avata
import matplotlib.pyplot as plt
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# --- Seaded ---------------------------------------------------------------
LINN = "Tallinn"
LAIUS = 59.437
PIKKUS = 24.7536
AJAVOOND = "Europe/Tallinn"

OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"
ELERING_URL = "https://dashboard.elering.ee/api/nps/price"

ANDMEFAIL = "data.csv"
DIAGRAMM1 = "diagram1.png"
DIAGRAMM2 = "diagram2.png"
DIAGRAMM3 = "diagram3.png"

TIMEOUT = 30


def loo_sessioon():
    """Üks korduvkasutatav ühendus, mis proovib ajutiste vigade (429, 5xx) korral uuesti."""
    kordused = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    sessioon = requests.Session()
    sessioon.mount("https://", HTTPAdapter(max_retries=kordused))
    return sessioon


SESSIOON = loo_sessioon()


# --- 1. Andmete pärimine ---------------------------------------------------
def tee_paring(url, params):
    """Teeb GET-päringu ja tagastab JSON-i. Vea korral lõpetab programmi selge teatega."""
    try:
        vastus = SESSIOON.get(url, params=params, timeout=TIMEOUT)
        vastus.raise_for_status()
        return vastus.json()
    except requests.exceptions.Timeout:
        sys.exit(f"VIGA: päring aadressile {url} aegus.")
    except requests.exceptions.RetryError:
        sys.exit(f"VIGA: server {url} ei vastanud ka pärast korduskatseid.")
    except requests.exceptions.ConnectionError:
        sys.exit(f"VIGA: ei saanud ühendust aadressiga {url}. Kontrolli internetiühendust.")
    except requests.exceptions.HTTPError as viga:
        sys.exit(f"VIGA: server vastas veaga {viga.response.status_code}: {viga.response.text[:200]}")
    except ValueError:
        sys.exit(f"VIGA: vastus aadressilt {url} ei olnud korrektne JSON.")


def pari_ilm(algus, lopp):
    """Pärib Open-Meteo arhiivist tunnipõhise temperatuuri ja tuulekiiruse."""
    params = {
        "latitude": LAIUS,
        "longitude": PIKKUS,
        "start_date": algus.isoformat(),
        "end_date": lopp.isoformat(),
        "hourly": "temperature_2m,wind_speed_10m",
        "wind_speed_unit": "ms",  # tuulekiirus m/s (vaikimisi km/h)
        "timezone": "UTC",
    }
    andmed = tee_paring(OPEN_METEO_URL, params)

    if "hourly" not in andmed:
        sys.exit(f"VIGA: Open-Meteo vastuses puudub 'hourly' plokk: {andmed.get('reason', andmed)}")

    tunnid = andmed["hourly"]
    df = pd.DataFrame(
        {
            "aeg": pd.to_datetime(tunnid["time"], utc=True),
            "temperatuur": tunnid["temperature_2m"],
            "tuulekiirus": tunnid["wind_speed_10m"],
        }
    )
    print(f"Open-Meteo: saadi {len(df)} tunnirida.")
    return df


def pari_elektrihind(algus, lopp):
    """Pärib Eleringi API-st Eesti börsihinnad (€/MWh)."""
    params = {
        "start": datetime.combine(algus, datetime.min.time(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "end": datetime.combine(lopp + timedelta(days=1), datetime.min.time(), timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        ),
    }
    andmed = tee_paring(ELERING_URL, params)

    if not andmed.get("success") or "ee" not in andmed.get("data", {}):
        sys.exit("VIGA: Eleringi vastuses puuduvad Eesti hinnaandmed.")

    df = pd.DataFrame(andmed["data"]["ee"])
    # timestamp on Unixi aeg sekundites -> teisendame kuupäevaks
    df["aeg"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
    df = df.rename(columns={"price": "hind"})[["aeg", "hind"]]
    print(f"Elering: saadi {len(df)} hinnarida.")
    return df


# --- 2. Andmete töötlemine -------------------------------------------------
def puhasta_ja_uhenda(ilm, hind, algus, lopp):
    """Puhastab andmed ja ühendab need tunni alusel."""
    # Teisendame arvudeks; vigased väärtused muutuvad NaN-iks
    for veerg in ["temperatuur", "tuulekiirus"]:
        ilm[veerg] = pd.to_numeric(ilm[veerg], errors="coerce")
    hind["hind"] = pd.to_numeric(hind["hind"], errors="coerce")

    # Alates 2025. aasta oktoobrist on börsil 15-minutilised hinnad.
    # Ühtlustame tunnipõhiseks (tunni keskmine), et need sobiksid ilmaandmetega.
    hind["aeg"] = hind["aeg"].dt.floor("h")
    hind = hind.groupby("aeg", as_index=False)["hind"].mean()

    # Ühendamine ühise tunnuse (kuupäev + kellaaeg) alusel
    df = pd.merge(ilm, hind, on="aeg", how="inner")

    enne = len(df)
    df = df.dropna(subset=["temperatuur", "tuulekiirus", "hind"])
    if enne - len(df):
        print(f"Eemaldati {enne - len(df)} puuduvate väärtustega rida.")

    # Kohalik aeg tundide analüüsiks; jätame alles ainult valitud Eesti kalendripäevad
    df["aeg"] = df["aeg"].dt.tz_convert(AJAVOOND)
    df["kuupaev"] = df["aeg"].dt.date
    df = df[(df["kuupaev"] >= algus) & (df["kuupaev"] <= lopp)].copy()

    if df.empty:
        sys.exit("VIGA: pärast ühendamist ei jäänud ühtegi rida. Kontrolli perioodi.")
    df["tund"] = df["aeg"].dt.hour
    df["tuuleklass"] = pd.cut(
        df["tuulekiirus"],
        bins=[-0.1, 3, 6, 100],
        labels=["nõrk (<3 m/s)", "mõõdukas (3–6 m/s)", "tugev (>6 m/s)"],
    )
    df["temperatuuriklass"] = pd.cut(
        df["temperatuur"],
        bins=[-100, -5, 0, 5, 100],
        labels=["< −5 °C", "−5…0 °C", "0…5 °C", "> 5 °C"],
    )
    return df.reset_index(drop=True)


def salvesta(df):
    valja = df.copy()
    valja["aeg"] = valja["aeg"].dt.strftime("%Y-%m-%d %H:%M")
    valja = valja[["aeg", "temperatuur", "tuulekiirus", "hind", "tund", "tuuleklass", "temperatuuriklass"]]
    valja.to_csv(ANDMEFAIL, index=False, encoding="utf-8")
    print(f"Kombineeritud andmed salvestati faili {ANDMEFAIL} ({len(valja)} rida).")


# --- 3. Analüüs ------------------------------------------------------------
def pealkiri(tekst):
    print("\n" + tekst)
    print("-" * len(tekst))


def analuusi(df):
    tulemused = {}

    # 1) Üldstatistika
    pealkiri("1. Üldstatistika")
    print(f"Periood: {df['aeg'].min():%d.%m.%Y} – {df['aeg'].max():%d.%m.%Y}, {len(df)} tundi")
    for veerg, uhik in [("hind", "€/MWh"), ("temperatuur", "°C"), ("tuulekiirus", "m/s")]:
        print(
            f"{veerg:12s} keskmine {df[veerg].mean():7.2f} {uhik}, "
            f"min {df[veerg].min():7.2f}, max {df[veerg].max():7.2f}"
        )

    # 2) Keskmine hind tuuleklassi järgi (mõlema API andmed)
    pealkiri("2. Keskmine elektrihind tuulekiiruse järgi")
    tuul = df.groupby("tuuleklass", observed=False)["hind"].agg(["mean", "count"])
    for klass, rida in tuul.iterrows():
        print(f"{klass:20s} {rida['mean']:7.2f} €/MWh  ({int(rida['count'])} tundi)")
    norgad = tuul["mean"].iloc[0]
    tugevad = tuul["mean"].iloc[-1]
    if pd.notna(norgad) and pd.notna(tugevad) and norgad:
        muutus = (tugevad - norgad) / norgad * 100
        print(f"Tugeva tuulega on hind nõrga tuulega võrreldes {muutus:+.1f}%.")
        tulemused["tuule_muutus"] = muutus

    # 3) Keskmine hind temperatuuriklassi järgi (mõlema API andmed)
    pealkiri("3. Keskmine elektrihind temperatuuri järgi")
    temp = df.groupby("temperatuuriklass", observed=False)["hind"].agg(["mean", "count"])
    for klass, rida in temp.iterrows():
        if rida["count"]:
            print(f"{klass:10s} {rida['mean']:7.2f} €/MWh  ({int(rida['count'])} tundi)")

    # 4) Korrelatsioonikordajad (Pearson)
    pealkiri("4. Korrelatsioon elektrihinnaga (Pearson r)")
    r_tuul = df["tuulekiirus"].corr(df["hind"])
    r_temp = df["temperatuur"].corr(df["hind"])
    print(f"tuulekiirus ↔ hind: r = {r_tuul:+.2f}  ({tugevus(r_tuul)})")
    print(f"temperatuur ↔ hind: r = {r_temp:+.2f}  ({tugevus(r_temp)})")
    tulemused["r_tuul"], tulemused["r_temp"] = r_tuul, r_temp

    # 5) Kõige kallimad ja odavamad tunnid ööpäevas
    pealkiri("5. Keskmine hind kellaaja järgi")
    tunnid = df.groupby("tund")["hind"].mean().sort_values()
    print("Odavaimad tunnid:  " + ", ".join(f"{t:02d}:00 ({h:.1f})" for t, h in tunnid.head(3).items()))
    print("Kalleimad tunnid:  " + ", ".join(f"{t:02d}:00 ({h:.1f})" for t, h in tunnid.tail(3)[::-1].items()))

    # 6) Äärmuslikud tunnid koos ilmaga
    pealkiri("6. Kõige kallim ja odavaim tund koos ilmaga")
    for nimi, idx in [("Kalleim", df["hind"].idxmax()), ("Odavaim", df["hind"].idxmin())]:
        r = df.loc[idx]
        print(
            f"{nimi}: {r['aeg']:%d.%m.%Y %H:%M} – {r['hind']:.2f} €/MWh, "
            f"{r['temperatuur']:.1f} °C, tuul {r['tuulekiirus']:.1f} m/s"
        )

    # 7) Trend: perioodi esimese ja viimase nädala võrdlus
    pealkiri("7. Trend perioodi jooksul")
    paevad = df.groupby("kuupaev")[["hind", "temperatuur", "tuulekiirus"]].mean()
    if len(paevad) >= 14:
        esimene, viimane = paevad.head(7).mean(), paevad.tail(7).mean()
        for veerg in ["hind", "temperatuur", "tuulekiirus"]:
            print(f"{veerg:12s} esimene nädal {esimene[veerg]:7.2f} → viimane nädal {viimane[veerg]:7.2f}")
        if esimene["hind"]:
            print(f"Hinna muutus: {(viimane['hind'] - esimene['hind']) / esimene['hind'] * 100:+.1f}%")
    else:
        print("Trendi arvutamiseks on vaja vähemalt 14 päeva andmeid.")

    return paevad, tunnid, tulemused


def tugevus(r):
    a = abs(r)
    if a < 0.1:
        return "seos puudub"
    if a < 0.3:
        return "nõrk seos"
    if a < 0.5:
        return "mõõdukas seos"
    return "tugev seos"


# --- 4. Diagrammid ---------------------------------------------------------
def joonista(df, paevad, tunnid):
    # Diagramm 1: päeva keskmine hind ja temperatuur ajas
    fig, ax1 = plt.subplots(figsize=(11, 5))
    ax1.plot(paevad.index, paevad["hind"], color="tab:red", marker="o", label="Elektrihind")
    ax1.set_ylabel("Päeva keskmine elektrihind (€/MWh)", color="tab:red")
    ax2 = ax1.twinx()
    ax2.plot(paevad.index, paevad["temperatuur"], color="tab:blue", marker="s", label="Temperatuur")
    ax2.set_ylabel("Päeva keskmine temperatuur (°C)", color="tab:blue")
    ax1.set_title(f"Elektrihind ja temperatuur ({LINN}), päeva keskmised")
    ax1.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(DIAGRAMM1, dpi=120)
    plt.close(fig)

    # Diagramm 2: tuulekiiruse ja hinna hajuvusdiagramm + trendijoon
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(df["tuulekiirus"], df["hind"], alpha=0.35, s=14, color="tab:green")
    x, y = df["tuulekiirus"], df["hind"]
    tous = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    vabaliige = y.mean() - tous * x.mean()
    xs = pd.Series([x.min(), x.max()])
    ax.plot(xs, vabaliige + tous * xs, color="black", linewidth=2,
            label=f"Trendijoon (r = {x.corr(y):+.2f})")
    ax.set_xlabel("Tuulekiirus (m/s)")
    ax.set_ylabel("Elektrihind (€/MWh)")
    ax.set_title("Tuulekiiruse ja elektrihinna seos (tunniandmed)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(DIAGRAMM2, dpi=120)
    plt.close(fig)

    # Diagramm 3 (lisa): keskmine hind kellaaja järgi
    fig, ax = plt.subplots(figsize=(10, 5))
    tunnid_jrk = tunnid.sort_index()
    ax.bar(tunnid_jrk.index, tunnid_jrk.values, color="tab:orange")
    ax.set_xticks(range(24))
    ax.set_xlabel("Kellaaeg (Eesti aeg)")
    ax.set_ylabel("Keskmine elektrihind (€/MWh)")
    ax.set_title("Keskmine elektrihind kellaaja järgi")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(DIAGRAMM3, dpi=120)
    plt.close(fig)

    print(f"\nDiagrammid salvestati: {DIAGRAMM1}, {DIAGRAMM2}, {DIAGRAMM3}")


# --- Põhiprogramm ----------------------------------------------------------
def loe_argumendid():
    # Open-Meteo arhiivi andmed jõuavad kohale u 5-päevase viitega (+1 päev varu)
    vaikimisi_lopp = date.today() - timedelta(days=7)
    vaikimisi_algus = vaikimisi_lopp - timedelta(days=29)

    parser = argparse.ArgumentParser(description="Ilma ja elektrihinna analüüs")
    parser.add_argument("--start", type=date.fromisoformat, default=vaikimisi_algus, help="algus (AAAA-KK-PP)")
    parser.add_argument("--end", type=date.fromisoformat, default=vaikimisi_lopp, help="lõpp (AAAA-KK-PP)")
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("algkuupäev peab olema enne lõppkuupäeva")
    return args.start, args.end


def main():
    algus, lopp = loe_argumendid()
    print(f"Analüüsitav periood: {algus} – {lopp}\n")

    # Päringud on UTC-s, analüüs Eesti ajas: küsime ühe päeva varu mõlemalt poolt,
    # et iga Eesti kalendripäev oleks täielik, ja lõikame hiljem täpselt välja.
    varu = timedelta(days=1)
    ilm = pari_ilm(algus - varu, lopp + varu)
    hind = pari_elektrihind(algus - varu, lopp + varu)

    df = puhasta_ja_uhenda(ilm, hind, algus, lopp)
    salvesta(df)

    paevad, tunnid, _ = analuusi(df)
    joonista(df, paevad, tunnid)


if __name__ == "__main__":
    main()
