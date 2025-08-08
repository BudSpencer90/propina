
import streamlit as st
import pandas as pd
from datetime import datetime, date, time, timedelta
import os
import io
import matplotlib.pyplot as plt

st.set_page_config(page_title="Pianificatore Giornaliero Pro", page_icon="🗓️", layout="wide")

DATA_DIR = "data"
DATA_FILE = os.path.join(DATA_DIR, "pianificazioni.csv")
os.makedirs(DATA_DIR, exist_ok=True)

COLUMNS = [
    "Data", "Ora inizio", "Ora fine", "Attività", "Cliente/Progetto", "Luogo",
    "Priorità", "Tipo", "Stato", "Note"
]

PRIORITA = ["Alta", "Media", "Bassa"]
TIPI = ["Visita", "Chiamata", "Email", "Amministrativo", "Preventivo", "Spostamento", "Altro"]
STATI = ["Da fare", "In corso", "Fatto", "Rinviato"]

TEMPLATES = {
    "Giro Showroom": [
        {"Attività":"Visita showroom A", "Tipo":"Visita", "Durata":60},
        {"Attività":"Spostamento", "Tipo":"Spostamento", "Durata":30},
        {"Attività":"Visita showroom B", "Tipo":"Visita", "Durata":60},
        {"Attività":"Follow-up email", "Tipo":"Email", "Durata":30},
    ],
    "Giorno Preventivi": [
        {"Attività":"Analisi richieste", "Tipo":"Amministrativo", "Durata":60},
        {"Attività":"Redazione preventivi", "Tipo":"Preventivo", "Durata":120},
        {"Attività":"Telefonate clienti", "Tipo":"Chiamata", "Durata":45},
        {"Attività":"Follow-up", "Tipo":"Email", "Durata":45},
    ],
    "Territorio (Nord)": [
        {"Attività":"Visita cliente Lombardia", "Tipo":"Visita", "Durata":90},
        {"Attività":"Spostamento", "Tipo":"Spostamento", "Durata":45},
        {"Attività":"Visita cliente Piemonte", "Tipo":"Visita", "Durata":90},
    ],
}

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            for c in COLUMNS:
                if c not in df.columns:
                    df[c] = ""
            return df[COLUMNS]
        except Exception:
            return pd.DataFrame(columns=COLUMNS)
    return pd.DataFrame(columns=COLUMNS)

def save_data(df: pd.DataFrame):
    df[COLUMNS].to_csv(DATA_FILE, index=False)

def to_minutes(hhmm):
    try:
        h, m = map(int, str(hhmm).split(":"))
        return h*60 + m
    except Exception:
        return None

def parse_time(s):
    try:
        return datetime.strptime(s, "%H:%M").time()
    except Exception:
        return None

def time_add(base: time, minutes: int) -> time:
    dt = datetime.combine(date.today(), base) + timedelta(minutes=minutes)
    return dt.time()

def export_ics(events):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//PlannerPro//IT//EN",
    ]
    now = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    for ev in events:
        uid = f"{hash((ev['start'], ev['end'], ev['summary']))}@plannerpro"
        lines += [
            "BEGIN:VEVENT",
            f"DTSTAMP:{now}",
            f"UID:{uid}",
            f"DTSTART:{ev['start']}",
            f"DTEND:{ev['end']}",
            f"SUMMARY:{ev['summary']}",
            f"DESCRIPTION:{ev.get('description','')}",
            f"LOCATION:{ev.get('location','')}",
            "END:VEVENT"
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines).encode("utf-8")

def df_for_date(df, d: date):
    return df[df["Data"] == d.strftime("%Y-%m-%d")].copy()

def df_for_week(df, d: date):
    monday = d - timedelta(days=d.weekday())
    sunday = monday + timedelta(days=6)
    mask = (pd.to_datetime(df["Data"]) >= pd.to_datetime(monday)) & (pd.to_datetime(df["Data"]) <= pd.to_datetime(sunday))
    return df[mask].copy(), monday, sunday

st.title("🗓️ Pianificatore delle giornate lavorative — Pro")
st.caption("Time-blocking visuale, template rapidi, esportazione calendario, report settimanali.")

df = load_data()

with st.sidebar:
    st.header("📅 Data & Filtri")
    selected_date = st.date_input("Seleziona la data", value=date.today(), format="DD/MM/YYYY")
    show_only_date = st.toggle("Mostra solo la data selezionata", value=True)

    st.divider()
    st.header("⚡ Template veloci")
    t_choice = st.selectbox("Seleziona template", list(TEMPLATES.keys()))
    start_time_tpl = st.time_input("Ora di partenza template", value=time(9,0))
    luogo_tpl = st.text_input("Luogo (opzionale)")
    cliente_tpl = st.text_input("Cliente/Progetto (opzionale)")
    if st.button("Aggiungi template alla giornata"):
        cur = start_time_tpl
        rows = []
        for blk in TEMPLATES[t_choice]:
            start = cur
            end = time_add(start, blk["Durata"])
            rows.append({
                "Data": selected_date.strftime("%Y-%m-%d"),
                "Ora inizio": start.strftime("%H:%M"),
                "Ora fine": end.strftime("%H:%M"),
                "Attività": blk["Attività"],
                "Cliente/Progetto": cliente_tpl,
                "Luogo": luogo_tpl,
                "Priorità": "Media",
                "Tipo": blk["Tipo"],
                "Stato": "Da fare",
                "Note": f"Da template {t_choice}",
            })
            cur = end
        df = pd.concat([df, pd.DataFrame(rows)], ignore_index=True)
        save_data(df)
        st.success("Template aggiunto!")

    st.divider()
    st.header("📤 Esporta")
    view_df_day = df_for_date(df, selected_date)
    events = []
    for _, r in view_df_day.iterrows():
        si = parse_time(str(r["Ora inizio"])) or time(9,0)
        sf = parse_time(str(r["Ora fine"])) or time_add(si, 30)
        st_dt = datetime.combine(selected_date, si).strftime("%Y%m%dT%H%M%S")
        en_dt = datetime.combine(selected_date, sf).strftime("%Y%m%dT%H%M%S")
        summary = f"{r['Attività']} — {r['Cliente/Progetto']}" if str(r['Cliente/Progetto']) else str(r["Attività"])
        events.append({
            "start": st_dt,
            "end": en_dt,
            "summary": summary,
            "description": f"Tipo: {r.get('Tipo','')} | Priorità: {r.get('Priorità','')} | Note: {r.get('Note','')}",
            "location": str(r.get("Luogo","")),
        })
    ics_bytes = export_ics(events)
    st.download_button("Scarica calendario del giorno (.ics)", data=ics_bytes, file_name=f"agenda_{selected_date}.ics", mime="text/calendar")

    if st.button("⬇️ Esporta CSV attuale"):
        st.download_button("Scarica CSV", data=df.to_csv(index=False).encode("utf-8"), file_name="pianificazioni.csv", mime="text/csv")

    st.divider()
    st.header("ℹ️ Suggerimenti Mobile")
    st.write("Su iOS/Android, apri nel browser e usa **Aggiungi alla schermata Home** per un accesso rapido.")

st.subheader(f"Agenda del {selected_date.strftime('%d/%m/%Y')}")

with st.expander("➕ Aggiungi attività", expanded=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        ora_inizio = st.time_input("Ora inizio", value=time(9, 0), key="oi")
        priorita = st.selectbox("Priorità", PRIORITA, index=1, key="prio")
        tipo = st.selectbox("Tipo", TIPI, index=0, key="tipo")
    with col2:
        ora_fine = st.time_input("Ora fine", value=time(10, 0), key="of")
        cliente = st.text_input("Cliente/Progetto", key="cli")
        luogo = st.text_input("Luogo", key="luo")
    with col3:
        attivita = st.text_input("Attività", placeholder="Es. visita showroom, preventivo, follow-up", key="att")
        stato = st.selectbox("Stato", STATI, index=0, key="sta")
        note = st.text_area("Note", height=80, key="not")

    add = st.button("Aggiungi", key="add_btn")
    if add:
        new_row = {
            "Data": selected_date.strftime("%Y-%m-%d"),
            "Ora inizio": ora_inizio.strftime("%H:%M"),
            "Ora fine": ora_fine.strftime("%H:%M"),
            "Attività": attivita,
            "Cliente/Progetto": cliente,
            "Luogo": luogo,
            "Priorità": priorita,
            "Tipo": tipo,
            "Stato": stato,
            "Note": note,
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        save_data(df)
        st.success("Attività aggiunta!")

view_df = df.copy()
if st.checkbox("Mostra solo le attività del giorno selezionato", value=True):
    view_df = view_df[view_df["Data"] == selected_date.strftime("%Y-%m-%d")]

priorita_order = {"Alta": 0, "Media": 1, "Bassa": 2}
try:
    view_df["Ord_prio"] = view_df["Priorità"].map(priorita_order).fillna(3)
    view_df["Ord_time"] = pd.to_datetime(view_df["Ora inizio"], format="%H:%M", errors="coerce")
    view_df = view_df.sort_values(by=["Data", "Ord_time", "Ord_prio"])
except Exception:
    pass

st.markdown("### 📋 Elenco attività")
st.dataframe(view_df.drop(columns=[c for c in ["Ord_prio", "Ord_time"] if c in view_df.columns]), use_container_width=True)

st.markdown("### 📆 Time-blocking giornaliero")
day_blocks = view_df.copy()
if not day_blocks.empty:
    fig, ax = plt.subplots(figsize=(10, 1.5 + 0.3*len(day_blocks)))
    start_day = 6*60
    end_day = 22*60
    y = 0
    for _, r in day_blocks.iterrows():
        def to_minutes2(val):
            try:
                h, m = map(int, str(val).split(":"))
                return h*60 + m
            except Exception:
                return None
        si = to_minutes2(r.get("Ora inizio"))
        sf = to_minutes2(r.get("Ora fine"))
        if si is None or sf is None: 
            continue
        ax.broken_barh([(si, max(sf-si, 1))], (y, 0.8))
        label = f"{r.get('Ora inizio','')}–{r.get('Ora fine','')}  {r.get('Attività','')}"
        ax.text(si + 2, y + 0.4, label, va='center', ha='left', fontsize=8)
        y += 1
    ax.set_ylim(0, max(1, y))
    ax.set_xlim(start_day, end_day)
    ax.set_yticks([])
    xticks = list(range(start_day, end_day+1, 60))
    xticklabels = [f"{h:02d}:00" for h in range(6, 23)]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xticklabels, rotation=0)
    ax.set_xlabel("Orario")
    st.pyplot(fig)
else:
    st.info("Aggiungi attività con orari per vedere il time-blocking.")

st.markdown("### ⏱️ Riepilogo tempo per giornata")
dd = view_df.copy()
total_minutes = 0
tipi_minutes = {}
def to_minutes3(hhmm):
    try:
        h, m = map(int, str(hhmm).split(":"))
        return h*60 + m
    except Exception:
        return None

for _, r in dd.iterrows():
    si = to_minutes3(r.get("Ora inizio"))
    sf = to_minutes3(r.get("Ora fine"))
    if si is not None and sf is not None and sf >= si:
        dur = sf - si
        total_minutes += dur
        t = r.get("Tipo", "Altro") or "Altro"
        tipi_minutes[t] = tipi_minutes.get(t, 0) + dur

colx, coly = st.columns(2)
with colx:
    st.metric("Tempo pianificato", f"{total_minutes//60}h {total_minutes%60:02d}m")
    if total_minutes < 8*60:
        st.caption("Sotto le 8 ore: margine per aggiungere attività.")
    elif total_minutes > 9*60:
        st.caption("Sopra le 9 ore: giornata molto piena.")

with coly:
    if tipi_minutes:
        breakdown = pd.DataFrame(
            [{"Tipo": k, "Minuti": v, "Ore": round(v/60, 2)} for k, v in sorted(tipi_minutes.items(), key=lambda x: -x[1])]
        )
        st.dataframe(breakdown, use_container_width=True)
    else:
        st.info("Aggiungi attività con orari per vedere il breakdown.")

st.markdown("---")
st.header("📈 Report settimanale")
week_df, w_monday, w_sunday = df_for_week(df, selected_date)
st.caption(f"Settimana: {w_monday.strftime('%d/%m/%Y')} – {w_sunday.strftime('%d/%m/%Y')}")
if week_df.empty:
    st.info("Nessun dato per la settimana selezionata.")
else:
    def row_minutes(r):
        try:
            h1, m1 = map(int, str(r.get("Ora inizio")).split(":"))
            h2, m2 = map(int, str(r.get("Ora fine")).split(":"))
            return max((h2*60+m2) - (h1*60+m1), 0)
        except Exception:
            return 0
    week_df["Minuti"] = week_df.apply(row_minutes, axis=1)
    week_df["Ore"] = week_df["Minuti"] / 60.0

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Ore totali", f"{int(week_df['Minuti'].sum()//60)}h {int(week_df['Minuti'].sum()%60):02d}m")
    with c2:
        by_tipo = week_df.groupby("Tipo")["Ore"].sum().sort_values(ascending=False)
        st.write("Per **Tipo**")
        st.dataframe(by_tipo.reset_index(), use_container_width=True)
        fig1, ax1 = plt.subplots(figsize=(6,3))
        ax1.bar(by_tipo.index.astype(str), by_tipo.values)
        ax1.set_title("Ore per Tipo (settimana)")
        ax1.set_xlabel("Tipo")
        ax1.set_ylabel("Ore")
        plt.xticks(rotation=15)
        st.pyplot(fig1)
    with c3:
        by_cliente = week_df.groupby("Cliente/Progetto")["Ore"].sum().sort_values(ascending=False)
        st.write("Per **Cliente/Progetto**")
        st.dataframe(by_cliente.reset_index(), use_container_width=True)
        fig2, ax2 = plt.subplots(figsize=(6,3))
        ax2.bar(by_cliente.index.astype(str), by_cliente.values)
        ax2.set_title("Ore per Cliente/Progetto (settimana)")
        ax2.set_xlabel("Cliente/Progetto")
        ax2.set_ylabel("Ore")
        plt.xticks(rotation=15)
        st.pyplot(fig2)

    st.markdown("#### Download report settimana")
    st.download_button("Scarica CSV settimana", data=week_df.to_csv(index=False).encode("utf-8"),
                       file_name=f"report_settimanale_{w_monday}_{w_sunday}.csv", mime="text/csv")

    week_events = []
    for _, r in week_df.iterrows():
        d = datetime.strptime(r["Data"], "%Y-%m-%d").date()
        si = parse_time(str(r["Ora inizio"])) or time(9,0)
        sf = parse_time(str(r["Ora fine"])) or time_add(si, 30)
        st_dt = datetime.combine(d, si).strftime("%Y%m%dT%H%M%S")
        en_dt = datetime.combine(d, sf).strftime("%Y%m%dT%H%M%S")
        summary = f"{r['Attività']} — {r['Cliente/Progetto']}" if str(r['Cliente/Progetto']) else str(r["Attività"])
        week_events.append({
            "start": st_dt,
            "end": en_dt,
            "summary": summary,
            "description": f"Tipo: {r.get('Tipo','')} | Priorità: {r.get('Priorità','')} | Note: {r.get('Note','')}",
            "location": str(r.get("Luogo","")),
        })
    ics_week_bytes = export_ics(week_events)
    st.download_button("Scarica calendario della settimana (.ics)", data=ics_week_bytes,
                       file_name=f"agenda_settimana_{w_monday}_{w_sunday}.ics", mime="text/calendar")

st.markdown("---")
st.caption("Made with ❤️ • I dati sono salvati in /data/pianificazioni.csv nella cartella dell'app.")
