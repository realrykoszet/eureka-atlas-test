# NQ po spadkach BTC — analiza z 6 grudnia 2026

Pytanie: jak NQ reagował po dużych spadkach bitcoina w weekend.

Sytuacja wyjściowa (piątek 4.12.2026): NQ zamknął się na 26 937,75 (−2,6% w piątek). BTC w chwili zamknięcia NQ
(17:00 Nowy Jork) był na ok. 47 950 $, w dwie godziny spadł do 41 825 $, sobotni dołek 40 876 $,
w niedzielę rano ok. 43 850 $ (−8,6% od zamknięcia NQ, −16,8% od czwartkowego zamknięcia doby).

## Wniosek

Brak przewagi co do kierunku poniedziałku (na plus i na minus po równo). Wyraźna jest zmienność:
zakres pierwszej sesji około trzy razy szerszy niż zwykle, luka na otwarciu najczęściej ujemna.

## Dane dzienne, 2020–2026 (360 weekendów)

| Grupa | Ile razy | Luka (mediana) | Poniedziałek na plus | Dołek poniedziałku (mediana) | Zakres poniedziałku (mediana) |
|---|---|---|---|---|---|
| Wszystkie weekendy | 360 | 0,00% | 61% | −0,7% | 1,8% |
| NQ w piątek −2% lub gorzej | 32 | −0,15% | 72% | −1,3% | 2,7% |
| BTC czw.–niedz. −10% lub gorzej | 10 | −0,35% | 50% | −3,7% | 4,4% |
| BTC czw.–niedz. −10% i NQ w piątek −1% | 6 | −0,75% | 50% | −5,0% | 5,8% |

Sześć przypadków z ostatniej grupy: 6.03.2020, 27.03.2020, 3.12.2021, 21.01.2022, 10.06.2022, 2.08.2024.

## Dane godzinowe, grudzień 2024 – listopad 2026 (86 weekendów)

Okno BTC: piątek 17:00 → niedziela 18:00 czasu nowojorskiego (dokładnie wtedy, gdy NQ jest zamknięty).

| Grupa | Ile razy | Luka (mediana) | Luka ujemna | Pierwsza doba na plus | Dołek (mediana) | Zakres (mediana) |
|---|---|---|---|---|---|---|
| Wszystkie weekendy | 86 | 0,0% | 45% | 63% | −0,6% | 1,9% |
| BTC −3% lub gorzej | 10 | −0,9% | 80% | 50% | −2,3% | 3,3% |
| BTC −5% lub gorzej | 2 | −1,6% | 2 z 2 | 1 z 2 | −5,3% | 7,6% |

Korelacja weekendowego ruchu BTC z luką NQ: 0,47; z wynikiem pierwszej doby: 0,2.

## Zastrzeżenia

- Mała próba: 6–10 przypadków to trop, nie reguła.
- BTC raczej nie jest przyczyną: przypadki historyczne to okresy ogólnej paniki (COVID, bessa 2022, sierpień 2024).
- Brak odpowiednika dla obecnej skali: największy spadek BTC w oknie godzinowym to −6,9% (marzec 2025).
- Lata 2014–2019 pominięte we wnioskach (BTC i Nasdaq nie chodziły razem, otwarcia NQ w danych wyglądają na niedokładne).
- `NQ=F` to kontrakt ciągły z Yahoo bez korekty na zmianę serii; „poniedziałek" obejmuje niedzielną sesję wieczorną.
- Dane dzienne nie pokazują kolejności ruchów w ciągu dnia.

## Pliki

- `dane/` — notowania z Yahoo pobrane 6.12.2026: BTC-USD i NQ=F, dzienne (od 2014) i godzinowe (ok. 2 lata); `btc_now_1h.csv` to ostatnie 5 dni BTC.
- `pobierz.py` — ponowne pobranie danych.
- `analiza_dzienna.py`, `analiza_godzinowa.py` — obliczenia; pełne wydruki i tabele w `wyniki/`.

To nie jest porada inwestycyjna.
