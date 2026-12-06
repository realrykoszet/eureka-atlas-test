"""NQ w dwoch sesjach przed decyzja Fed (zwykle poniedzialek i wtorek) oraz w srode do 14:00 NY.
Dane dzienne 2015-2026 (decyzje_fed.csv z analiza_fed.py) i godzinowe z ok. 2 lat."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); D = f"{H}/../btc_nq_weekend/dane"
n = pd.read_csv(f"{D}/NQF_1d.csv", index_col=0, parse_dates=True).dropna(subset=["Close"])
w = pd.read_csv(f"{H}/decyzje_fed.csv"); c = n.Close; idx = n.index
ret = c.pct_change(); rng = (n.High - n.Low) / c.shift(1)
rows = []
for d, typ in zip(w.data, w.typ):
    i = idx.get_loc(pd.Timestamp(d))
    rows.append(dict(data=d, typ=typ, d2=ret.iloc[i-2], d1=ret.iloc[i-1], r2=rng.iloc[i-2], r1=rng.iloc[i-1],
                     razem=c.iloc[i-1]/c.iloc[i-3]-1, dzien=ret.iloc[i]))
x = pd.DataFrame(rows); x.to_csv(f"{H}/przed_decyzja.csv", index=False)
a = ret["2015":]; ar = rng["2015":]
print(f"Zwykly dzien 2015+: mediana {a.median()*100:+.2f}% plus {100*(a>0).mean():.0f}% zakres med {ar.median()*100:.2f}% | dwa dni razem med {(c/c.shift(2)-1)['2015':].median()*100:+.2f}% plus {100*((c/c.shift(2)-1)['2015':]>0).mean():.0f}%")
def s(v, nm):
    print(f"{nm:26s} n={len(v):3d} | 2 dni przed: med {v.d2.median()*100:+.2f}% plus {100*(v.d2>0).mean():.0f}% zakres {v.r2.median()*100:.2f}% | dzien przed: med {v.d1.median()*100:+.2f}% plus {100*(v.d1>0).mean():.0f}% zakres {v.r1.median()*100:.2f}% | oba razem med {v.razem.median()*100:+.2f}% sred {v.razem.mean()*100:+.2f}% plus {100*(v.razem>0).mean():.0f}%")
s(x, "wszystkie posiedzenia")
for t in ["podwyzka", "bez zmian", "obnizka"]: s(x[x.typ == t], t)
s(x[x.data >= "2022"], "wszystkie 2022-2026"); s(x[(x.typ == "podwyzka") & (x.data >= "2022")], "podwyzki 2022-2026")
print("zgodnosc kierunku: 2 dni przed (razem) vs dzien decyzji:", round(100*((x.razem>0)==(x.dzien>0)).mean()), "% | korelacja", round(x.razem.corr(x.dzien), 2))
# godzinowe: sroda 9:30->14:00 i 14:00->16:00
h = pd.read_csv(f"{D}/NQF_1h.csv", index_col=0); h.index = pd.to_datetime(h.index, utc=True).tz_convert("America/New_York")
rr = []
for d, typ in zip(w.data, w.typ):
    day = h[d:d]
    if len(day) == 0: continue
    am = day.between_time("09:00", "13:59"); pm = day.between_time("14:00", "15:59")
    if len(am) < 4 or len(pm) < 2: continue
    o = am.Open.iloc[0]
    rr.append(dict(data=d, typ=typ, przed=am.Close.iloc[-1]/o-1, zakres_przed=(am.High.max()-am.Low.min())/o,
                   po=pm.Close.iloc[-1]/pm.Open.iloc[0]-1, zakres_po=(pm.High.max()-pm.Low.min())/o))
g = pd.DataFrame(rr)
for k in g.columns[2:]: g[k] = (g[k]*100).round(2)
print("\nDzien decyzji, dane godzinowe (w %): przed = 9:00-14:00 NY, po = 14:00-16:00 NY"); print(g.to_string(index=False))
print("mediany:", g[["zakres_przed", "zakres_po"]].median().to_dict(), "| przed na plus", round(100*(g.przed>0).mean()), "%")
