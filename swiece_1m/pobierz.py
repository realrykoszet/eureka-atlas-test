"""Zapisuje swiece 1-minutowe NQ=F z Yahoo (ostatnie 7 dni) do plikow dziennych. Istniejacy plik jest nadpisywany tylko wtedy,
gdy nowy ma co najmniej tyle samo swiec (Yahoo obcina najstarszy dzien)."""
import os, time, pandas as pd, yfinance as yf
H = os.path.dirname(os.path.abspath(__file__))
for a in range(6):
    h = yf.Ticker("NQ=F").history(period="7d", interval="1m", prepost=True)
    if len(h): break
    time.sleep(20)
h.index = h.index.tz_convert("America/New_York"); h = h[["Open", "High", "Low", "Close", "Volume"]]
for d, g in h.groupby(h.index.date):
    f = f"{H}/NQ_1m_{d}.csv"; old = len(pd.read_csv(f)) if os.path.exists(f) else 0
    if len(g) >= old: g.to_csv(f); print(d, "zapisano", len(g), "(bylo", old, ")")
    else: print(d, "pominieto: nowy krotszy", len(g), "<", old)
d = h.index[-1].date(); s = h[h.index.date == d].between_time("09:30", "15:59")
if len(s): print("sesja", d, "open", s.Open.iloc[0], "high", s.High.max(), s.High.idxmax().strftime("%H:%M"), "low", s.Low.min(), s.Low.idxmin().strftime("%H:%M"), "close", s.Close.iloc[-1])
