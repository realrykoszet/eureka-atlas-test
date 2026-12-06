"""Po duzym dniu spadkowym NQ: jak czesto cena wraca do 45% i 85% zakresu tego dnia (liczone od dolka),
zanim wybije dolek, i jak czesto potem robi nowy dolek. Dane dzienne NQ=F 2015-2026.
Zdarzenie: dzien <= -2% i zamkniecie w dolnych 25% zakresu dnia.
Wersja zwykla: jesli tego samego dnia padl i cel, i dolek - liczymy jako trafienie. Ostrozna: jako porazke."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
n = pd.read_csv(f"{H}/../btc_nq_weekend/dane/NQF_1d.csv", index_col=0, parse_dates=True).dropna(subset=["Close"])["2015":]
r = n.Close.pct_change(); pos = (n.Close - n.Low) / (n.High - n.Low)
ev = n.index[(r <= -0.02) & (pos <= 0.25)]
rows = []
for t in ev:
    i = n.index.get_loc(t)
    if i + 10 >= len(n): continue
    hi, lo = n.High.iloc[i], n.Low.iloc[i]; rg = hi - lo
    d = dict(data=t.date(), spadek=r.iloc[i], zakres=rg / n.Close.iloc[i-1])
    for lvl in (0.45, 0.85):
        tgt = lo + lvl * rg
        for N in (1, 3, 5):
            res = "nie"; 
            for j in range(i+1, i+1+N):
                up, dn = n.High.iloc[j] >= tgt, n.Low.iloc[j] < lo
                if up and dn: res = "niepewne"; break
                if up: res = "tak"; break
                if dn: res = "dolek"; break
            d[f"c{int(lvl*100)}_{N}"] = res
            if N == 5:
                d[f"dzien{int(lvl*100)}"] = j if res in ("tak", "niepewne") else None
    # po dojsciu do 85% (w 5 sesji): czy w kolejnych 10 sesjach nowy dolek ponizej dolka dnia spadkowego
    j = d["dzien85"]
    d["nowy_dolek_po85"] = None if j is None or j + 10 >= len(n) else bool(n.Low.iloc[j+1:j+11].min() < lo)
    j = d["dzien45"]
    d["nowy_dolek_po45"] = None if j is None or j + 10 >= len(n) else bool(n.Low.iloc[j+1:j+11].min() < lo)
    d["nowy_dolek_10"] = bool(n.Low.iloc[i+1:i+11].min() < lo)
    rows.append(d)
w = pd.DataFrame(rows); w.to_csv(f"{H}/odbicie_po_spadku.csv", index=False)
def rep(x, nm):
    print(f"\n== {nm}: {len(x)} dni spadkowych, mediana spadku {x.spadek.median()*100:.1f}%, zakresu {x.zakres.median()*100:.1f}%")
    for lvl in (45, 85):
        for N in (1, 3, 5):
            v = x[f"c{lvl}_{N}"].value_counts()
            t, u, dl, no = v.get("tak", 0), v.get("niepewne", 0), v.get("dolek", 0), v.get("nie", 0)
            print(f"  powrot do {lvl}% zakresu w {N} sesji: zwykla {100*(t+u)/len(x):.0f}% | ostrozna {100*t/len(x):.0f}% | najpierw nowy dolek {100*dl/len(x):.0f}% | ani jedno ani drugie {100*no/len(x):.0f}%")
    for lvl in (45, 85):
        y = x[f"nowy_dolek_po{lvl}"].dropna()
        print(f"  po dojsciu do {lvl}% (w 5 sesji): nowy dolek w kolejnych 10 sesjach {100*y.mean():.0f}% (n={len(y)})")
    print(f"  nowy dolek w 10 sesjach po dniu spadkowym (bez warunku): {100*x.nowy_dolek_10.mean():.0f}%")
rep(w, "2015-2026"); rep(w[w.data >= pd.Timestamp('2020-01-01').date()], "2020-2026")
rep(w[(w.data >= pd.Timestamp('2020-01-01').date()) & (w.data.map(lambda d: d.weekday()) == 4)], "2020-2026, tylko piatki")
