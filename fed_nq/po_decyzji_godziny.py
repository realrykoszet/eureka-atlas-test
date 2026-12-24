"""Dzien decyzji Fed, dane godzinowe NQ (ok. 2 lata): ruch 14:00-15:00 NY (decyzja + poczatek konferencji) i 15:00-16:00 (reszta konferencji i koniec sesji)."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
h = pd.read_csv(f"{H}/../btc_nq_weekend/dane/NQF_1h.csv", index_col=0); h.index = pd.to_datetime(h.index, utc=True).tz_convert("America/New_York")
w = pd.read_csv(f"{H}/decyzje_fed.csv"); rows = []
for d, typ in zip(w.data, w.typ):
    g = h[d:d]
    try: a, b, c = g.between_time("13:00", "13:59").iloc[0], g.between_time("14:00", "14:59").iloc[0], g.between_time("15:00", "15:59").iloc[0]
    except IndexError: continue
    p = a.Close
    rows.append(dict(data=d, typ=typ, h14=b.Close/p-1, rng14=(b.High-b.Low)/p, h15=c.Close/b.Close-1, rng15=(c.High-c.Low)/p, max_gora=(max(b.High, c.High)-p)/p, max_dol=(p-min(b.Low, c.Low))/p, obie_strony=min(max(b.High, c.High)-p, p-min(b.Low, c.Low))/p))
x = pd.DataFrame(rows); x.to_csv(f"{H}/po_decyzji_godziny.csv", index=False)
print(f"n={len(x)} | 14-15: zakres med {x.rng14.median()*100:.2f}%, na plus {100*(x.h14>0).mean():.0f}% | 15-16: zakres med {x.rng15.median()*100:.2f}%, na plus {100*(x.h15>0).mean():.0f}%")
print(f"druga godzina w przeciwna strone niz pierwsza: {100*((x.h14>0)!=(x.h15>0)).mean():.0f}% | wynik 14-16 w te sama strone co 14-15: {100*(((1+x.h14)*(1+x.h15)-1>0)==(x.h14>0)).mean():.0f}%")
print(f"ruch w obie strony od ceny z 14:00 (mniejsza z dwoch odleglosci): mediana {x.obie_strony.median()*100:.2f}%, co najmniej 0,13% (ok. 35 pkt) w obie strony: {100*(x.obie_strony>=0.0013).mean():.0f}%, co najmniej 0,19% (ok. 50 pkt): {100*(x.obie_strony>=0.0019).mean():.0f}%")
y = x.copy()
for c in y.columns[2:]: y[c] = (y[c]*100).round(2)
print(y.to_string(index=False))
