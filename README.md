# Pianificatore Giornaliero Pro (Streamlit)

Web-app per pianificare le giornate lavorative: time-blocking, template rapidi, export .ics, report settimanali.

## Avvio locale
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy su Streamlit Community Cloud
1. Crea un account GitHub e una repository pubblica, es. `planner-pro` (user: **BudSpencer90**).
2. Carica in repo questi file: `app.py`, `requirements.txt`, `README.md`.
3. (Opzionale) **NON** caricare i dati locali: la cartella `data/` è esclusa da `.gitignore`.
4. Vai su https://streamlit.io/cloud → Sign in with GitHub → New app → seleziona la repo → file principale `app.py` → Deploy.
5. Apri l’URL pubblico su iPhone → Condividi → Aggiungi a Schermata Home.

## Dati
- I dati locali sono salvati in `data/pianificazioni.csv`. Su Streamlit Cloud, i dati sono temporanei: usa i bottoni di esportazione (.csv / .ics).
