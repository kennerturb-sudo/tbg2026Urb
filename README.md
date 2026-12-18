# Ilm ja elektri börsihind Eestis

Iseseisev töö aines *Programmeerimise alused ja automatiseerimine (Python)*.

## Teema ja uurimisküsimused

Kuidas on ilmastikutingimused seotud elektri börsihinnaga Eestis? Vaatlusperiood: **2026. aasta november** (Tallinn).

1. Milline on keskmine elektrihind nõrga, keskmise ja tugeva tuulega?
2. Kas madalama temperatuuriga kaasneb kõrgem elektrihind?
3. Millistel kellaaegadel on elektrihind kõige kõrgem ja madalaim?
4. Kas tuulekiiruse ja elektrihinna vahel esineb statistiline seos ning kui tugev see on?

## Kasutatud API-d

| API | Mida kasutatakse | Autentimine |
|---|---|---|
| [Open-Meteo Archive](https://open-meteo.com/en/docs/historical-weather-api) | tunnine temperatuur (°C) ja tuulekiirus 10 m kõrgusel (m/s) | pole vaja |
| [Elering Dashboard](https://dashboard.elering.ee/assets/api-doc.html) | Nord Pooli börsihind Eesti piirkonnas (€/MWh) | pole vaja |

## Andmete kombineerimise põhimõte

- Mõlemad allikad päritakse samale perioodile, aeg teisendatakse **UTC-ks**.
- Elering võib anda hindu 15-minutilise sammuga, need keskmistatakse **tunni keskmiseks**.
- Andmed ühendatakse **tunni alusel** (inner join); puuduvate väärtustega read eemaldatakse.
- Analüüsiks teisendatakse aeg Eesti ajaks (`Europe/Tallinn`), et kellaajad oleksid tõlgendatavad.
- Tulemus on failis `data.csv` (veerud: `datetime_local`, `temperature_c`, `wind_ms`, `price_eur_mwh`).

## Käivitamine

```bash
pip install -r requirements.txt
python main.py
```

Valikud: `--start`, `--end` (periood), `--lat`, `--lon` (asukoht), `--area` (hinnapiirkond: `ee`, `lv`, `lt`, `fi`).
Näide: `python main.py --start 2026-10-01 --end 2026-10-31 --lat 58.378 --lon 26.729`

API võtmeid ei ole vaja ja repositooriumis ei ole saladusi.

## Analüüsi tulemused

> TÄIDA pärast `python main.py` käivitamist, kopeerides arvud programmi väljundist.

- Keskmine hind nõrga tuulega: **… €/MWh**, keskmise tuulega: **… €/MWh**, tugeva tuulega: **… €/MWh** (muutus: **…%**).
- Külmemate tundide keskmine hind: **… €/MWh**, soojemate tundide keskmine hind: **… €/MWh**.
- Korrelatsioon hinna ja tuulekiiruse vahel: Pearson **…**, Spearman **…**; hinna ja temperatuuri vahel: Pearson **…**, Spearman **…**.
- Regressioon: hind = **…** · tuul + **…** (R² = **…**); iga +1 m/s tuult ≈ **…** €/MWh.
- Kalleimad kellaajad: **…**; odavaimad kellaajad: **…**.

### Diagrammid

![Hind ja temperatuur](diagram1.png)
![Tuul ja hind](diagram2.png)
![Hind kellaaja järgi](diagram3.png)

## Järeldused

> TÄIDA oma tulemuste põhjal. Mõtle sõnastustes näiteks nii:

1. Tuulekiiruse ja hinna seos: … (suund, tugevus, mida see tähendab; sellega saab seletada tuuleenergia pakkumist).
2. Temperatuuri mõju: … (kas külmemate tundide hind on kõrgem ja kui palju).
3. Kellaaja mõju: … (nt hommiku- ja õhtutipud tarbimises).

## Piirangud

- Statistiline seos **ei tähenda põhjuslikku seost**: hinda mõjutavad ka tarbimine, impordi/ekspordi võimsused, Soome ja Läti hinnad, gaasi- ja CO₂-hind, tehnilised remondid jm.
- Kasutatud on ühe linna (Tallinn) ilma; tuuleenergia toodetakse mujal Eestis ja naaberriikides.
- Ajavahemik on lühike (üks kuu), tulemused ei pruugi kehtida teistel aastaaegadel.
- Tunniandmed on omavahel autokorreleeritud, mistõttu korrelatsiooni usaldusvahemikud oleksid tegelikult laiemad, kui lihtne arvutus näitab.
- Reanalüüsil põhinev ajalooline ilmaandmestik ei ole identne tegelike mõõtmistega.
