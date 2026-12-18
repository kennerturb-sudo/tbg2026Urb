# Ilmastik ja elektri börsihind Eestis

Python • Iseseisev töö: andmeanalüüs avalike API-de põhjal

## Teema ja uurimisküsimused

Kuidas on ilmastikutingimused (temperatuur ja tuulekiirus) seotud elektri börsihinnaga Eestis?

1. Milline on keskmine elektrihind nõrga, mõõduka ja tugeva tuulega?
2. Kas madalama temperatuuriga kaasneb kõrgem elektrihind?
3. Millistel kellaaegadel on elektrihind kõige kõrgem ja madalaim?
4. Kas tuulekiiruse ja elektrihinna vahel on statistiline seos?

## Kasutatud API-d

| API | Mida pärin | Autentimine |
|-----|------------|-------------|
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Tallinna tunnipõhine temperatuur (°C) ja tuulekiirus 10 m kõrgusel (m/s) | Ei ole vaja |
| [Elering Dashboard API](https://dashboard.elering.ee/assets/api-doc.html) | Nord Pooli börsihind Eesti hinnapiirkonnas (€/MWh) | Ei ole vaja |

HTTP-päringud tehakse teegiga `requests` ühe korduvkasutatava sessiooni kaudu. Ajutiste vigade (429, 5xx) korral proovitakse automaatselt kuni 3 korda uuesti. Iga päringu puhul kontrollitakse vastuse olekukoodi, aegumist, ühenduse vigu ja JSON-i korrektsust.

## Andmete töötlemine ja kombineerimine

- Open-Meteo annab ajad ISO-vormingus, Elering Unixi ajatemplitena (sekundid). Mõlemad teisendatakse UTC-ajaks.
- Alates 2025. aasta oktoobrist on börsil 15-minutilised hinnad. Need koondatakse tunni keskmiseks, et need sobiksid tunnipõhiste ilmaandmetega.
- Väärtused teisendatakse arvudeks. Puuduvate või vigaste väärtustega read eemaldatakse.
- **Andmed ühendatakse kuupäeva ja kellaaja (tunni) alusel** (`pandas.merge`). Seejärel teisendatakse aeg Eesti ajaks. Kuna API-d töötavad UTC-s, küsitakse üks päev varu mõlemalt poolt ja jäetakse alles täpselt valitud Eesti kalendripäevad.
- Lisatakse tuletatud tunnused: kellaaeg, tuuleklass (nõrk < 3 m/s, mõõdukas 3–6 m/s, tugev > 6 m/s) ja temperatuuriklass.
- Kombineeritud andmestik salvestatakse faili `data.csv`.

## Käivitamine

```bash
pip install -r requirements.txt
python main.py                                   # viimased 30 päeva
python main.py --start 2026-11-01 --end 2026-11-30   # oma periood
```

Programm loob failid `data.csv`, `diagram1.png`, `diagram2.png` ja `diagram3.png` ning prindib analüüsi tulemused terminali.

## Analüüsi tulemused

Periood: 13.11.2026–12.12.2026 (Eesti aja järgi), kokku 720 tundi.

Samad tulemused saab käsuga `python main.py --start 2026-11-13 --end 2026-12-12`.

| Näitaja | Keskmine | Min | Max |
|---------|----------|-----|-----|
| Elektrihind (€/MWh) | 147,87 | 10,49 | 340,16 |
| Temperatuur (°C) | 2,09 | −4,10 | 8,00 |
| Tuulekiirus (m/s) | 4,79 | 0,46 | 8,48 |

**Keskmine hind tuulekiiruse järgi** (kasutab mõlema API andmeid):

| Tuul | Keskmine hind | Tunde |
|------|---------------|-------|
| nõrk (< 3 m/s) | 183,64 €/MWh | 76 |
| mõõdukas (3–6 m/s) | 152,20 €/MWh | 519 |
| tugev (> 6 m/s) | 108,15 €/MWh | 125 |

Tugeva tuulega oli hind nõrga tuulega võrreldes **41,1% madalam**.

**Keskmine hind temperatuuri järgi:**

| Temperatuur | Keskmine hind | Tunde |
|-------------|---------------|-------|
| −5…0 °C | 168,66 €/MWh | 169 |
| 0…5 °C | 144,31 €/MWh | 468 |
| > 5 °C | 125,63 €/MWh | 83 |

**Korrelatsioonikordajad (Pearson r):**

- tuulekiirus ↔ hind: **r = −0,34** (mõõdukas negatiivne seos)
- temperatuur ↔ hind: **r = −0,21** (nõrk negatiivne seos)

**Kellaajad:** odavaimad tunnid olid 00:00, 03:00 ja 04:00 (~103–107 €/MWh), kalleimad 15:00–17:00 (~179–190 €/MWh).

**Äärmused:**

- Kalleim tund: 26.11.2026 kell 15:00, 340,16 €/MWh. Temperatuur 0,3 °C, tuul 3,2 m/s.
- Odavaim tund: 15.11.2026 kell 13:00, 10,49 €/MWh. Temperatuur 8,0 °C, tuul 7,0 m/s.

**Trend:** esimese ja viimase nädala võrdluses tõusis keskmine hind 119,16 → 162,24 €/MWh (**+36,2%**). Samal ajal langes keskmine temperatuur 3,92 → 0,63 °C ja tuulekiirus 5,35 → 4,63 m/s.

## Diagrammid

**Diagramm 1:** päeva keskmine elektrihind ja temperatuur ajas.

![Elektrihind ja temperatuur](diagram1.png)

**Diagramm 2:** tuulekiiruse ja elektrihinna hajuvusdiagramm koos trendijoonega.

![Tuulekiirus ja elektrihind](diagram2.png)

**Diagramm 3 (lisa):** keskmine elektrihind kellaaja järgi.

![Hind kellaaja järgi](diagram3.png)

## Järeldused

1. **Tuul langetab elektrihinda.** Tugeva tuulega tundidel oli keskmine hind ligi 41% madalam kui nõrga tuulega tundidel. Tuulekiiruse ja hinna vahel on mõõdukas negatiivne seos (r = −0,34). See on kooskõlas sellega, et tuuleelektri tootmise hind on madal ja suurem tuuletoodang tõrjub turult kallimad tootjad välja.
2. **Külmemal ajal on elekter kallim.** Miinuskraadidega tundidel oli keskmine hind ~168 €/MWh, üle 5 °C juures ~126 €/MWh. Seos on nõrgem kui tuulega (r = −0,21), kuid perioodi lõpu jahenemisega kaasnes ka hinna tõus (+36%).
3. **Ilmast tugevam mõjur on kellaaeg.** Pärastlõunased tunnid (15–17) olid keskmiselt peaaegu kaks korda kallimad kui öötunnid. Tarbimise ööpäevane rütm mõjutab hinda vähemalt sama palju kui ilm.
4. **Äärmused tekivad ilmastiku kombinatsioonist.** Perioodi odavaim tund langes tugeva tuule ja sooja ilmaga ajale, kalleim külma ja nõrga tuulega pärastlõunale.

## Piirangud

- **Korrelatsioon ei tähenda põhjuslikkust.** Hinda mõjutavad ka tarbimine, päikeseenergia, ühenduste võimsus naaberriikidega, gaasi ja CO₂ hind, Soome ja Läti turuolukord jpm. Neid tegureid ei ole analüüsis arvestatud.
- Ilmaandmed on ühe punkti (Tallinn) kohta, kuid tuuleparke on üle Eesti ja kogu Nord Pooli piirkonnas. Tallinna tuul peegeldab tegelikku tuuletoodangut vaid osaliselt.
- Periood on lühike (30 päeva, üks aastaaeg). Teistel aastaaegadel võivad seosed olla teistsugused.
- Tuulekiirus on 10 m kõrgusel, tuulikud töötavad ~100 m kõrgusel.
- Pearsoni korrelatsioon mõõdab ainult lineaarset seost.
- Tulemused muutuvad, kui programmi käivitada teise perioodiga.

## Failid

| Fail | Sisu |
|------|------|
| `main.py` | Programmi lähtekood |
| `data.csv` | Kombineeritud andmestik |
| `diagram1.png` | Hind ja temperatuur ajas |
| `diagram2.png` | Tuulekiiruse ja hinna seos |
| `diagram3.png` | Hind kellaaja järgi (lisa) |
| `README.md` | Töö kirjeldus ja järeldused |
| `requirements.txt` | Kasutatud välised teegid |
