"""Po duzym dniu spadkowym NQ (<= -2%, zamkniecie w dolnych 25% zakresu): jak czesto cena wraca do 52% zakresu dnia
(odpowiednik 27 300 po piatku 4.12.2026), jesli dopuscimy lekkie poglebienie dolka (tolerancja w % zakresu dnia).
Zwykla: dzien, w ktorym padl i cel, i przekroczenie tolerancji = trafienie. Ostrozna = porazka.
Dodatkowo: czy cel padl w ogole w N sesji (bez warunku) i jak gleboko cena zeszla pod dolek przed dojsciem do celu."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
n = pd.read_csv(f"{H}/../btc_nq_weekend/dane/NQF_1d.csv", index_col=0, parse_dates=True).dropna(subset=["Close"])["2015":]
r = n.Close.pct_change(); pos = (n.Close - n.Low) / (n.High - n.Low)
ev = [t for t in n.index[(r <= -0.02) & (pos <= 0.25)] if n.index.get_loc(t) + 10 < len(n)]
LVL = 0.52
def run(evs, nm):
    print(f"\n== {nm}: {len(evs)} dni")
    for tol in (0.0, 0.10, 0.20, 0.40):
        for N in (3, 5, 10):
            hit = amb = 0
            for t in evs:
                i = n.index.get_loc(t); hi, lo = n.High.iloc[i], n.Low.iloc[i]; rg = hi - lo
                tgt, stop = lo + LVL * rg, lo - tol * rg
                for j in range(i+1, i+1+N):
                    up, dn = n.High.iloc[j] >= tgt, n.Low.iloc[j] < stop
                    if up and dn: amb += 1; break
                    if up: hit += 1; break
                    if dn: break
            print(f"  tolerancja {tol*100:3.0f}% zakresu, {N:2d} sesji: zwykla {100*(hit+amb)/len(evs):.0f}% | ostrozna {100*hit/len(evs):.0f}%")
    for N in (3, 5, 10):
        got = []; dd = []
        for t in evs:
            i = n.index.get_loc(t); hi, lo = n.High.iloc[i], n.Low.iloc[i]; rg = hi - lo; tgt = lo + LVL * rg
            js = [j for j in range(i+1, i+1+N) if n.High.iloc[j] >= tgt]
            got.append(bool(js))
            if js: dd.append(max(0, (lo - n.Low.iloc[i+1:js[0]+1].min()) / rg))
        s = pd.Series(dd)
        print(f"  cel osiagniety w ogole w {N} sesji: {100*sum(got)/len(evs):.0f}% | poglebienie pod dolek po drodze (w % zakresu dnia, z dniem trafienia): mediana {s.median()*100:.0f}%, 75. percentyl {s.quantile(.75)*100:.0f}%, bez poglebienia {100*(s==0).mean():.0f}%")
run(ev, "2015-2026"); run([t for t in ev if t.year >= 2020], "2020-2026")
run([t for t in ev if t.year >= 2020 and t.weekday() == 4], "2020-2026 tylko piatki")
