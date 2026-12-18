# Bitcoini hinnamuutus eurodes ja dollarites

Python • Iseseisev töö: andmeanalüüs avalike API-de põhjal

## Teema ja uurimisküsimused

Kuidas erineb Bitcoini hinnamuutus eurodes ja dollarites?

1. Kui palju muutus Bitcoini hind aasta jooksul dollarites ja kui palju eurodes?
2. Kas Bitcoin on eurodes või dollarites mõõdetuna kõikuvam (volatiilsem)?
3. Kui suure osa erinevusest seletab EUR/USD vahetuskursi muutus?
4. Millistel kuudel oli erinevus valuutade vahel suurim?

## Kasutatud API-d

| API | Mida pärin | Autentimine |
|-----|------------|-------------|
| [CoinGecko](https://docs.coingecko.com/reference/coins-id-market-chart) | Bitcoini päevahind USD-s ja EUR-is (viimased 365 päeva) | Ei ole vaja |
| [Frankfurter](https://frankfurter.dev/) | Euroopa Keskpanga EUR/USD vahetuskurss | Ei ole vaja |

Päringud tehakse teegiga `requests`. Iga päringu puhul kontrollitakse olekukoodi (sh päringupiirangut 429), aegumist, ühenduse vigu ja JSON-i korrektsust.

## Andmete töötlemine ja kombineerimine

- CoinGecko annab ajad millisekundites (Unixi aeg). Need teisendatakse kuupäevadeks ja iga päeva kohta jäetakse üks hind.
- Frankfurter annab kursid kuupäeva järgi.
- **Andmed ühendatakse kuupäeva alusel.**
- Keskpank ei avalda kurssi nädalavahetustel ja pühadel, kuid Bitcoinil on hind iga päev. Puuduv kurss (111 päeva) täidetakse eelmise tööpäeva kursiga.
- Arvutatakse päevased ja kuised muutused protsentides.
- Mõlema API andmetest arvutatakse Bitcoini eurohind: `dollarihind / EUR/USD kurss`.
- Kombineeritud andmestik salvestatakse faili `data.csv`.

## Käivitamine

```bash
pip install -r requirements.txt
python main.py              # viimased 365 päeva
python main.py --paevad 180 # lühem periood
```

CoinGecko tasuta API annab ainult viimased kuni 365 päeva. Seetõttu annab programm igal päeval veidi teise tulemuse. Allolevad tulemused on käivitusest 18.12.2026 ja vastavad failile `data.csv`.

## Analüüsi tulemused

Periood: 19.12.2025–18.12.2026, kokku 365 päeva.

**Muutus kogu perioodi jooksul:**

| | Algus | Lõpp | Muutus |
|---|------|------|--------|
| Bitcoin USD | 85 450 $ | 44 774 $ | **−47,6%** |
| Bitcoin EUR | 72 956 € | 41 727 € | **−42,8%** |
| EUR/USD kurss | 1,1712 | 1,0711 | −8,5% |

**Päevased muutused (volatiilsus):**

| Valuuta | Keskmine | Standardhälve | Suurim tõus | Suurim langus |
|---------|----------|---------------|-------------|---------------|
| USD | −0,14% | 2,55% | +11,9% | −14,2% |
| EUR | −0,12% | 2,49% | +11,6% | −14,4% |

EUR/USD kursi päevane standardhälve oli vaid 0,29%.

**Korrelatsioon (Pearson r):**

- Bitcoini päevamuutus USD ↔ EUR: r = +0,993
- Bitcoini päevamuutus USD ↔ EUR/USD kursi muutus: r = +0,133

**Kontroll:** API-de andmetest arvutatud eurohind erines CoinGecko enda eurohinnast keskmiselt −0,02% (suurim erinevus 1,02%). Kahe allika andmed on kooskõlas.

**Kuude kaupa:** suurim erinevus oli märtsis 2026. Dollarites langes Bitcoin 0,5%, eurodes tõusis 2,7% (vahe +3,1 protsendipunkti), sest euro nõrgenes samal kuul 2,6%.

## Diagrammid

**Diagramm 1:** Bitcoini hind indeksina (algus = 100) dollarites ja eurodes ning EUR/USD kurss.

![Hinnaindeks](diagram1.png)

**Diagramm 2:** Bitcoini kuine hinnamuutus dollarites ja eurodes.

![Kuine muutus](diagram2.png)

## Järeldused

1. **Euroopa investor kaotas vähem.** Dollarites langes Bitcoin aastaga 47,6%, eurodes 42,8%. Vahe (~4,8 protsendipunkti) tuleb peamiselt sellest, et euro nõrgenes dollari suhtes 8,5%. Euro nõrgenemine pehmendas eurodes arvestava investori kahjumit.
2. **Valuuta mõju on väike võrreldes Bitcoini enda kõikumisega.** Bitcoini päevane kõikumine (~2,5%) on umbes 9 korda suurem kui EUR/USD kursi kõikumine (0,29%). Seetõttu liiguvad päevamuutused mõlemas valuutas peaaegu identselt (r = 0,993).
3. **Üksikutel kuudel võib valuuta muuta isegi suunda.** Märtsis 2026 oli Bitcoin dollarites miinuses, kuid eurodes plussis. Lühikesel perioodil võib valuutakurss muuta järeldust, kas hind tõusis või langes.
4. **Kursi suund ennustas erinevuse suunda igal kuul.** Kõigil 8 kuul, mil euro nõrgenes, oli Bitcoini tulemus eurodes parem kui dollarites. Kõigil 5 kuul, mil euro tugevnes, oli see halvem. See on uus teadmine, mida ühest API-st üksi ei saaks.

## Piirangud

- **Korrelatsioon ei tähenda põhjuslikkust.** Nõrk seos Bitcoini ja kursi muutuste vahel (r = 0,13) ei tähenda, et üks mõjutaks teist. Mõlemat võivad mõjutada samad tegurid, näiteks USA intressimäärad.
- Nädalavahetustel ja pühadel kurssi ei avaldata. Nende päevade kurss on eelmise tööpäeva oma, mis võib päevamuutusi veidi moonutada.
- CoinGecko päevahind on ühe kellaaja hind, keskpanga kurss aga avaldatakse ~16:00 Kesk-Euroopa aja järgi. Ajastus ei ole täpselt sama.
- Analüüs katab ainult ühe aasta, mil Bitcoin langes tugevalt. Teisel perioodil võib tulemus olla teine.
- Tulemused muutuvad, kui programmi käivitada teisel päeval.

## Failid

| Fail | Sisu |
|------|------|
| `main.py` | Programmi lähtekood |
| `data.csv` | Kombineeritud andmestik |
| `diagram1.png` | Hinnaindeks USD vs EUR ja kurss |
| `diagram2.png` | Kuine hinnamuutus USD vs EUR |
| `README.md` | Töö kirjeldus ja järeldused |
| `requirements.txt` | Kasutatud välised teegid |
