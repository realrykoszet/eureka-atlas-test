"""NQ, dane godzinowe z ok. 2 lat: dni, w ktorych o 12:00 NY cena jest w dolnych 25% zakresu sesji (9:00-12:00)
i ponizej poprzedniego zamkniecia o co najmniej 1%. Co dzialo sie od 12:00 do 16:00?"""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
h = pd.read_csv(f"{H}/../btc_nq_weekend/dane/NQF_1h.csv", index_col=0); h.index = pd.to_datetime(h.index, utc=True).tz_convert("America/New_York")
rows = []; prev = None
for d, g in h.groupby(h.index.date):
    am = g.between_time("09:00", "11:59"); pm = g.between_time("12:00", "15:59")
    if len(am) == 3 and len(pm) == 4 and prev is not None:
        p = am.Close.iloc[-1]; hi, lo = am.High.max(), am.Low.min()
        rows.append(dict(data=d, vs_prev=p/prev-1, pos=(p-lo)/(hi-lo) if hi > lo else .5, rng_am=(hi-lo)/prev, pm=pm.Close.iloc[-1]/p-1,
                         pm_up=(pm.High.max()-p)/p, pm_dn=(p-pm.Low.min())/p, nowy_dolek=pm.Low.min() < lo, powrot_polowa=pm.High.max() >= (hi+lo)/2))
    c = g.between_time("15:00", "16:59")
    if len(c): prev = c.Close.iloc[-1]
w = pd.DataFrame(rows)
def s(x, nm): print(f"{nm:42s} n={len(x):3d} | 12-16 med {x.pm.median()*100:+.2f}% plus {100*(x.pm>0).mean():.0f}% | max w gore med {x.pm_up.median()*100:.2f}% | max w dol med {x.pm_dn.median()*100:.2f}% | nowy dolek {100*x.nowy_dolek.mean():.0f}% | powrot do polowy zakresu {100*x.powrot_polowa.mean():.0f}%")
s(w, "wszystkie dni")
s(w[w.vs_prev <= -0.01], "o 12:00 ponizej -1%")
s(w[(w.vs_prev <= -0.01) & (w.pos <= 0.25)], "ponizej -1% i przy dolku sesji")
s(w[(w.vs_prev <= -0.01) & (w.pos > 0.25)], "ponizej -1%, ale nie przy dolku")
x = w[(w.vs_prev <= -0.01) & (w.pos <= 0.25)].copy()
for c in ["vs_prev", "rng_am", "pm", "pm_up", "pm_dn"]: x[c] = (x[c]*100).round(2)
print(x.drop(columns="pos").to_string(index=False))
