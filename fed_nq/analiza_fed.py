"""NQ w dniach decyzji Fed (2015-2026), dane dzienne NQ=F z Yahoo (../btc_nq_weekend/dane/NQF_1d.csv).
dzien = zamkniecie dnia decyzji / poprzednie zamkniecie; nast = nastepny dzien; po5 = 5 sesji po decyzji;
przed5 = 5 sesji przed decyzja; zakres = (max-min)/poprzednie zamkniecie."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
n = pd.read_csv(f"{H}/../btc_nq_weekend/dane/NQF_1d.csv", index_col=0, parse_dates=True).dropna(subset=["Close"])
M = """2015: 01-28 03-18 04-29 06-17 07-29 09-17 10-28 12-16
2016: 01-27 03-16 04-27 06-15 07-27 09-21 11-02 12-14
2017: 02-01 03-15 05-03 06-14 07-26 09-20 11-01 12-13
2018: 01-31 03-21 05-02 06-13 08-01 09-26 11-08 12-19
2019: 01-30 03-20 05-01 06-19 07-31 09-18 10-30 12-11
2020: 01-29 04-29 06-10 07-29 09-16 11-05 12-16
2021: 01-27 03-17 04-28 06-16 07-28 09-22 11-03 12-15
2022: 01-26 03-16 05-04 06-15 07-27 09-21 11-02 12-14
2023: 02-01 03-22 05-03 06-14 07-26 09-20 11-01 12-13
2024: 01-31 03-20 05-01 06-12 07-31 09-18 11-07 12-18
2025: 01-29 03-19 05-07 06-18 07-30 09-17 10-29 12-10
2026: 01-28 03-18 04-29 06-17 07-29 09-16 10-28"""
HIKE = "2015-12-16 2016-12-14 2017-03-15 2017-06-14 2017-12-13 2018-03-21 2018-06-13 2018-09-26 2018-12-19 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-07-26 2026-09-16".split()
CUT = "2019-07-31 2019-09-18 2019-10-30 2024-09-18 2024-11-07 2024-12-18 2025-09-17 2025-10-29 2025-12-10".split()
dates = [f"{l[:4]}-{d}" for l in M.splitlines() for d in l[6:].split()]
c = n.Close; idx = n.index; rows = []
for d in dates:
    t = pd.Timestamp(d)
    if t not in idx: print("brak", d); continue
    i = idx.get_loc(t)
    if i + 5 >= len(idx): continue
    p = c.iloc[i-1]
    rows.append(dict(data=d, typ="podwyzka" if d in HIKE else "obnizka" if d in CUT else "bez zmian",
        przed5=p/c.iloc[i-6]-1, dzien=c.iloc[i]/p-1, zakres=(n.High.iloc[i]-n.Low.iloc[i])/p,
        nast=c.iloc[i+1]/c.iloc[i]-1, po5=c.iloc[i+5]/c.iloc[i]-1))
w = pd.DataFrame(rows); w.to_csv(f"{H}/decyzje_fed.csv", index=False)
r = c.pct_change(); print(f"Wszystkie dni 2015+: n={len(r['2015':])} mediana {r['2015':].median()*100:+.2f}% na plus {100*(r['2015':]>0).mean():.0f}% | 5 sesji mediana {(c.shift(-5)/c-1)['2015':].median()*100:+.2f}%")
def s(x, nm):
    print(f"{nm:34s} n={len(x):3d} | dzien med {x.dzien.median()*100:+.2f}% plus {100*(x.dzien>0).mean():.0f}% | zakres med {x.zakres.median()*100:.2f}% | nast. dzien med {x.nast.median()*100:+.2f}% plus {100*(x.nast>0).mean():.0f}% | 5 sesji po med {x.po5.median()*100:+.2f}% sred {x.po5.mean()*100:+.2f}% plus {100*(x.po5>0).mean():.0f}%")
for t in ["podwyzka", "bez zmian", "obnizka"]: s(w[w.typ == t], t)
h = w[w.typ == "podwyzka"]
s(h[h.data < "2019"], "podwyzki 2015-2018"); s(h[h.data >= "2022"], "podwyzki 2022-2026")
s(h[h.przed5 <= -0.02], "podwyzka po spadku >=2% w 5 sesji")
s(h[h.przed5 > 0], "podwyzka po wzroscie w 5 sesji")
x = h.copy()
for k in ["przed5", "dzien", "zakres", "nast", "po5"]: x[k] = (x[k]*100).round(1)
print(x.to_string(index=False))
