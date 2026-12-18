# Zmiana serii kontraktu NQ w danych Yahoo

14 grudnia 2026 o 11:30 czasu nowojorskiego Yahoo przełączyło symbol `NQ=F` z serii grudniowej (NQZ26) na marcową (NQH27).
Seria marcowa była tego dnia o około 277 pkt wyżej.

- `NQ_1m_*.csv` do 14 grudnia włącznie: seria grudniowa (plik z 14 grudnia odtworzony z `NQZ26.CME`).
- `NQ_1m_*.csv` od 15 grudnia: seria marcowa.
- `NQZ26_1m_*` i `NQH27_1m_*` z 13–14 grudnia: obie serie obok siebie, do przeliczeń.

Poziomy gamma z 14 grudnia były liczone na serii grudniowej i tak zostały ocenione.
