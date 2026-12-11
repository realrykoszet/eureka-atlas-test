"""Ocena po sesji: co cena NQ zrobila przy poziomach gamma z danego dnia. Zasady ustalone z gory (7.12.2026):
- poziomy: gamma flip (laczny), 3 najwieksze sciany call i put z QQQ, najwieksza sciana call i put z NDX
- okno: sesja 9:30-16:00 NY (z flaga --noc takze handel nocny od 18:00 poprzedniego dnia), swiece 1-minutowe
- dotkniecie: swieca obejmuje poziom; liczy sie pierwsze dotkniecie w oknie
- w ciagu 30 minut po dotknieciu: 'zatrzymal' = cena cofnela sie o 40 pkt w strone, z ktorej przyszla, zanim przeszla 40 pkt dalej;
  'przebity' = odwrotnie; 'bez reakcji' = zadne z dwojga
Uzycie: python3 ocena.py AAAA-MM-DD [--noc]   (dopisuje do ocena_poziomow.csv)"""
import os, sys, json, pandas as pd, yfinance as yf
H = os.path.dirname(os.path.abspath(__file__)); day = sys.argv[1]; noc = "--noc" in sys.argv
r = json.load(open(f"{H}/poziomy/{day}.json")); q, n = r["instrumenty"]["QQQ"], r["instrumenty"]["^NDX"]
lv = [("flip", r["gamma_flip_nq"])] + [(f"call_qqq_{i+1}", x["nq"]) for i, x in enumerate(q["sciany_call"][:3])] + [(f"put_qqq_{i+1}", x["nq"]) for i, x in enumerate(q["sciany_put"][:3])] \
     + [("call_ndx_1", n["sciany_call"][0]["nq"]), ("put_ndx_1", n["sciany_put"][0]["nq"])]
f = f"{H}/../swiece_1m/NQ_1m_{day}.csv"
if os.path.exists(f) and "--pobierz" not in sys.argv:
    h = pd.read_csv(f, index_col=0); h.index = pd.to_datetime(h.index, utc=True).tz_convert("America/New_York")
    if noc:
        import glob
        prev = sorted(g for g in glob.glob(f"{H}/../swiece_1m/NQ_1m_*.csv") if g < f)[-1:]
        for g in prev:
            p = pd.read_csv(g, index_col=0); p.index = pd.to_datetime(p.index, utc=True).tz_convert("America/New_York"); h = pd.concat([p, h])
else:
    h = yf.Ticker("NQ=F").history(period="7d", interval="1m", prepost=True); h.index = h.index.tz_convert("America/New_York")
d = pd.Timestamp(day, tz="America/New_York")
w = h[(h.index >= (d - pd.Timedelta(hours=6) if noc else d + pd.Timedelta(hours=9, minutes=30))) & (h.index < d + pd.Timedelta(hours=16))]
rows = []
for nm, L in lv:
    if L is None or len(w) < 2: continue
    start = w.Open.iloc[0]; side = 1 if start < L else -1   # 1 = cena przychodzi od dolu
    t = w[(w.Low <= L) & (w.High >= L)]   # poprawka 7.12.2026: pierwsza swieca okna tez sie liczy
    row = dict(data=day, okno="noc+sesja" if noc else "sesja", poziom=nm, nq=L, start=start, dotkniety=len(t) > 0, czas=None, wynik="nie dotkniety", cofniecie=None, przejscie=None)
    if len(t):
        t0 = t.index[0]; a = w[(w.index >= t0) & (w.index <= t0 + pd.Timedelta(minutes=30))]; res = "bez reakcji"
        for _, b in a.iterrows():
            back = (L - b.Low) if side == 1 else (b.High - L); thru = (b.High - L) if side == 1 else (L - b.Low)
            if b.name == t0: back = 0   # poprawka 7.12.2026: w swiecy dotkniecia ruch po stronie nadejscia mogl byc przed dotknieciem
            if back >= 40 and thru >= 40: res = "niepewne"; break
            if back >= 40: res = "zatrzymal"; break
            if thru >= 40: res = "przebity"; break
        a2 = a[a.index > t0] if len(a) > 1 else a
        row.update(czas=t0.strftime("%H:%M"), wynik=res, cofniecie=round(float((L - a2.Low.min()) if side == 1 else (a2.High.max() - L)), 1), przejscie=round(float((a.High.max() - L) if side == 1 else (L - a.Low.min())), 1))
    rows.append(row)
x = pd.DataFrame(rows); print(x.to_string(index=False))
of = f"{H}/ocena_poziomow.csv"; old = pd.read_csv(of) if os.path.exists(of) else pd.DataFrame()
if len(old): old = old[~((old.data == day) & (old.okno == x.okno.iloc[0]))]
pd.concat([old, x], ignore_index=True).to_csv(of, index=False)
