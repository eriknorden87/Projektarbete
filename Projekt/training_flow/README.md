# 🏃‍♂️ Training Flow Analysis

Ett Python-skript för att analysera löpdata och identifiera samband mellan tempo, puls, sömn, temperatur och antal dagar sedan vila.  
Skriptet genererar sammanfattningar, korrelationsanalyser och flera visualiseringar som sparas i en `output`-mapp.

---

## 🚀 Funktioner

- Läser in och rengör träningsdata från CSV-fil  
- Beräknar:
  - Tempo (min/km)
  - Kategorisering efter tid på dagen (Morgon, Lunch, Kväll)
  - Dagar sedan senaste vilodag
- Använder cachad väderdata (JSON) för att lägga till temperatur per träningspass  
- Analyserar samband mellan:
  - Tempo och puls  
  - Tempo och sömn  
  - Tempo och temperatur  
  - Tempo och antal dagar sedan vila
- Skapar flera grafer och exporterar:
  - CSV-sammanfattningar  
  - En textanalysfil med automatiska insikter  
  - PNG-diagram för varje analys

---

## 📂 Filstruktur

```
training_flow/
│
├── data_(träningsdata CSV)/
│   └── runs_jul_aug_2025.csv
│
├── output/
│   ├── summary_tid.csv
│   ├── summary_vila.csv
│   ├── vilodags_analys.txt
│   ├── tempo_vs_vila.png
│   ├── tempo_vs_vilodagar.png
│   ├── tempo_vs_temp.png
│   ├── tempo_vs_somn.png
│   ├── tempo_vs_puls.png
│   ├── distans_graf.png
│   └── tempo_tid.png
│
├── weather_cache/
│   ├── 2025-07.json
│   └── 2025-08.json
│
├── training_analysis.py
├── README.md
└── requirements.txt
```

---

## ⚙️ Installation

1. **Klona repot**
   ```bash
   git clone https://github.com/<ditt-användarnamn>/training_flow.git
   cd training_flow
   ```

2. **Skapa ett virtuellt environment (valfritt men rekommenderat)**
   ```bash
   python -m venv venv
   source venv/bin/activate   # macOS/Linux
   venv\Scripts\activate      # Windows
   ```

3. **Installera beroenden**
   ```bash
   pip install -r requirements.txt
   ```

4. **Lägg till din CSV-fil**
   - Placera en fil med löpdata i `data_(träningsdata CSV)/`
   - Filen måste innehålla följande kolumner:
     ```
     datum, distans_km, tidsminuter, klockslag, puls_bpm, somn_timmar
     ```

---

## ▶️ Kör skriptet

Ändra filvägen i början av `training_analysis.py` om det behövs:
```python
file_path = r"C:\Projekt\training_flow\data_(träningsdata CSV)\runs_jul_aug_2025.csv"
```

Kör sedan:
```bash
python training_analysis.py
```

När körningen är klar sparas analyser och grafer i `output/`-mappen.

---

## 🧠 Exempel på utdata

**Terminalutskrift:**
```
=== Korrelationer mot tempo (min/km) ===
 Variabel   Korrelationskoefficient
 Puls                        0.62
 Temperatur                  0.38
 Sömn                       -0.45

🏁 Du presterar bäst efter 1 dagars vila (snittempo 4.45 min/km).
Vid 3 dagars träning utan paus försämras tempot med 7.2%.
Totalt 25 pass analyserade.
```

**Filer som skapas:**
- `summary_tid.csv` – snittdata per tid på dagen  
- `summary_vila.csv` – tempo och puls per antal träningsdagar  
- `vilodags_analys.txt` – textanalys av prestation beroende på vila  
- `tempo_vs_*.png` – grafer för olika korrelationer  

---

## 🌦️ Om väderdata

Skriptet använder JSON-cachefiler i mappen `weather_cache/` (ex. `2025-07.json`)  
för att undvika API-anrop och rate-limits. Om cachen saknas hoppar programmet över väderdelen.

---

## 🧰 Tekniker

- **Python** 3.9+
- **Pandas** för datahantering  
- **Matplotlib** för visualisering  
- **NumPy** för beräkningar  
- **Requests/JSON** för vädercache  

---

## 📄 Licens

MIT License – använd och anpassa fritt.
