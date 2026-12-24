"""Czy cena NQ reaguje przy okraglych poziomach QQQ co 5 $ (tam leza sciany opcji) czesciej niz przy poziomach 'pomiedzy' (x2,5 $)?
Dane: swiece 5-minutowe NQ=F i QQQ z Yahoo, ok. 60 dni. Sesja 9:30-16:00 NY. Przelicznik dzienny = mediana NQ/QQQ ze wspolnych swiec.
Zasada jak w ocena.py: pierwsze dotkniecie poziomu w sesji; 'zatrzymal' = cofniecie o 40 pkt w 30 min, zanim cena przeszla 40 pkt dalej;
w swiecy dotkniecia liczy sie tylko przejscie. Poziomy kontrolne nie sa scianami - jesli wynik jest taki sam, sciany nie dzialaja."""
import os, time, numpy as np, pandas as pd, yfinance as yf
H = os.path.dirname(os.path.abspath(__file__))
def get(tk):
    f = f"{H}/{tk.replace('=','')}_5m.csv"
    for a in range(5):
        h = yf.Ticker(tk).history(period="60d", interval="5m", prepost=True)
        if len(h): break
        time.sleep(20)
    h.index = h.index.tz_convert("America/New_York"); h = h[["Open", "High", "Low", "Close"]]; h.to_csv(f); return h
nq, qq = get("NQ=F"), get("QQQ")
rows = []
for d in sorted(set(nq.index.date)):
    w = nq[nq.index.date == d].between_time("09:30", "15:59"); q = qq[qq.index.date == d].between_time("09:30", "15:59")
    j = pd.concat([w.Close.rename("n"), q.Close.rename("q")], axis=1, join="inner").dropna()
    if len(w) < 70 or len(j) < 50: continue
    ratio = (j.n / j.q).median(); lo, hi = w.Low.min() / ratio, w.High.max() / ratio
    for kind, off in (("sciana", 0.0), ("kontrola", 2.5)):
        for k in np.arange(np.floor(lo / 5) * 5 + off, hi + 5, 5):
            L = k * ratio; start = w.Open.iloc[0]
            if abs(start - L) < 40: continue           # poziom tuz przy otwarciu: brak kierunku nadejscia
            side = 1 if start < L else -1
            t = w[(w.Low <= L) & (w.High >= L)]
            if not len(t): continue
            t0 = t.index[0]; a = w[(w.index >= t0) & (w.index <= t0 + pd.Timedelta(minutes=30))]; res = "bez reakcji"
            for ts, b in a.iterrows():
                back = (L - b.Low) if side == 1 else (b.High - L); thru = (b.High - L) if side == 1 else (L - b.Low)
                if ts == t0: back = 0
                if back >= 40 and thru >= 40: res = "niepewne"; break
                if back >= 40: res = "zatrzymal"; break
                if thru >= 40: res = "przebity"; break
            rows.append(dict(data=d, rodzaj=kind, qqq=k, nq=round(L), strona="od dolu" if side == 1 else "od gory", czas=t0.strftime("%H:%M"), wynik=res))
x = pd.DataFrame(rows); x.to_csv(f"{H}/wyniki.csv", index=False)
print("dni:", x.data.nunique(), "od", x.data.min(), "do", x.data.max())
t = pd.crosstab(x.rodzaj, x.wynik); t["razem"] = t.sum(axis=1)
t["zatrzymal % (z rozstrzygnietych)"] = (100 * t.get("zatrzymal", 0) / (t.get("zatrzymal", 0) + t.get("przebity", 0))).round(1)
t["zatrzymal % ostroznie (niepewne=przebity)"] = (100 * t.get("zatrzymal", 0) / (t.get("zatrzymal", 0) + t.get("przebity", 0) + t.get("niepewne", 0))).round(1)
print(t.to_string())
for s in ("od dolu", "od gory"):
    y = x[x.strona == s]; u = pd.crosstab(y.rodzaj, y.wynik); print(s, (100 * u.get("zatrzymal", 0) / (u.get("zatrzymal", 0) + u.get("przebity", 0))).round(1).to_dict(), u.sum(axis=1).to_dict())
# po dniach: w ilu dniach sciany wypadly lepiej niz kontrola
g = x[x.wynik.isin(["zatrzymal", "przebity"])].assign(z=lambda d: d.wynik == "zatrzymal").groupby(["data", "rodzaj"]).z.mean().unstack().dropna()
print("dni z oboma rodzajami:", len(g), "| sciany lepsze:", int((g.sciana > g.kontrola).sum()), "| kontrola lepsza:", int((g.sciana < g.kontrola).sum()), "| remis:", int((g.sciana == g.kontrola).sum()))
