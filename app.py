import streamlit as st
import pandas as pd

# =====================================================
# IMPORTS AUS DEINEM PROJEKT
# =====================================================
from scraper import fetch_journal_articles
from auswertung_1 import (
    run_method_classification,
    build_final_df,
    frequency_table,
    count_sentences,
    aggregate_method_counts,
    is_purely_descriptive
)

# =====================================================
# APP-TITEL
# =====================================================
st.title("Methodenanalyse wissenschaftlicher Journals")

st.caption(
    "Wortbasierte Methodenklassifikation mit Häufigkeitsanalyse zur Bewertung der methodischen Ausrichtung von Journals."
)

# =====================================================
# JOURNAL-AUSWAHL
# =====================================================
st.subheader("Journal auswählen")

journal_options = [
    "Journal of Industrial Ecology",
    "Journal of Cleaner Production",
    "Resources, Conservation and Recycling",
    "Ecological Economics",
    "Nature Sustainability",
]

selected_journal = st.selectbox(
    "Journal (aus Liste auswählen)",
    journal_options
)

custom_journal = st.text_input(
    "Oder anderes Journal eingeben (exakter Name bei Crossref)"
)

# Falls freier Text eingegeben wurde → überschreibt Auswahl
journal_name = custom_journal.strip() if custom_journal.strip() else selected_journal

# =====================================================
# BUTTON: DATEN LADEN & ANALYSIEREN
# =====================================================
if st.button("Daten laden & analysieren"):
    with st.spinner(f"Lade und analysiere Artikel aus: {journal_name}"):
        df_raw = fetch_journal_articles(journal_name)

        # Methodenklassifikation durchführen
        df_classified = run_method_classification(df_raw)

        # Finalen Analyse-DataFrame bauen
        final_df = build_final_df(df_classified)

        # In Session State speichern
        st.session_state["final_df"] = final_df
        st.session_state["journal_name"] = journal_name

# =====================================================
# HAUPTLOGIK – NUR WENN DATEN GELADEN SIND
# =====================================================
if "final_df" not in st.session_state:
    st.info(
        "Bitte zuerst ein Journal auswählen und auf "
        "**„Daten laden & analysieren“** klicken."
    )
    st.stop()

# =====================================================
# DATEN VORBEREITEN
# =====================================================
final_df = st.session_state["final_df"].copy()

st.caption(f" Aktives Journal: **{st.session_state['journal_name']}**")

# -----------------------------------------------------
# Volume numerisch aufbereiten
# -----------------------------------------------------
final_df["volume_num"] = pd.to_numeric(
    final_df["volume"], errors="coerce"
)

# =====================================================
# FILTER: VOLUME
# =====================================================
st.subheader("Filter")

volumes = (
    final_df["volume_num"]
    .dropna()
    .astype(int)
    .sort_values()
    .unique()
    .tolist()
)

selected_volume = st.selectbox(
    "Volume auswählen",
    ["Alle"] + volumes
)

if selected_volume != "Alle":
    final_df = final_df[final_df["volume_num"] == selected_volume]

# =====================================================
# ABSTRACT-FILTER: MINDESTANZAHL SÄTZE
# =====================================================
final_df["sentence_count"] = final_df["text"].apply(count_sentences)
final_df = final_df[final_df["sentence_count"] >= 3]

st.info(
    "Artikel mit Abstracts von weniger als **3 Sätzen** "
    "wurden automatisch herausgefiltert."
)

if final_df.empty:
    st.warning(
        "⚠️ Keine Artikel übrig. "
        "Alle Abstracts hatten weniger als 3 Sätze."
    )
    st.stop()

# =====================================================
# ARTIKELNUMMER VERGEBEN
# =====================================================
final_df = final_df.reset_index(drop=True)
final_df["article_no"] = final_df.index + 1


## Methoden filter einbauen


st.subheader("Methodenfilter")

method_filter = st.selectbox(
    "Methodischer Fokus",
    [
        "Alle",
        "Nur rein deskriptiv",
        "Deskriptiv-dominant",
        "Qualitative Arbeiten",
        "Fortgeschrittene Methoden",
        "Mehrere Methoden",
    ]
)

if method_filter == "Nur rein deskriptiv":
    final_df = final_df[final_df["purely_descriptive"]]

elif method_filter == "Deskriptiv-dominant":
    final_df = final_df[final_df["descriptive_dominant"]]

elif method_filter == "Qualitative Arbeiten":
    final_df = final_df[final_df["n_qualitative_terms"] > 0]

elif method_filter == "Fortgeschrittene Methoden":
    final_df = final_df[
        final_df["methodological_level"] == "Advanced or model-based"
    ]

elif method_filter == "Mehrere Methoden":
    final_df = final_df[final_df["method_group"] == "Multiple methods"]


# =====================================================
# SURVEY-FILTER
# =====================================================
st.subheader("Datenquelle")

survey_filter = st.selectbox(
    "Survey-Daten verwendet?",
    ["Alle", "Ja", "Nein"]
)

if survey_filter == "Ja":
    final_df = final_df[final_df["survey_data_used"] == True]

elif survey_filter == "Nein":
    final_df = final_df[final_df["survey_data_used"] == False]




# =====================================================
# THEMENFILTER
# =====================================================
st.subheader("Themenfilter")

themes = sorted(final_df["thematic_group"].dropna().unique().tolist())

selected_theme = st.selectbox(
    "Thematic group auswählen",
    ["Alle"] + themes
)

if selected_theme != "Alle":
    final_df = final_df[final_df["thematic_group"] == selected_theme]




# =====================================================
# PAPER-SUCHE
# =====================================================
st.subheader("Paper suchen")

search_query = st.text_input(
    "Suche nach Titel  (Teilwort genügt)",
    placeholder="z. B. life cycle, recycling, Müller"
)

if search_query:
    query = search_query.lower()
    final_df = final_df[
        final_df["title"].str.lower().str.contains(query, na=False)
        | final_df["authors"].str.lower().str.contains(query, na=False)
    ]




# =====================================================
# ERGEBNISTABELLE
# =====================================================
st.subheader("Ergebnisse – Übersicht")

st.dataframe(
    final_df[
        [
            "article_no",
            "authors",
            "title",
            "year",
            "volume",
            "thematic_group",
            "method_group",
            "methodological_level",
            "purely_descriptive",
            "survey_data_used",
            "descriptive_dominant",

            # Methodenzählungen
            "n_descriptive_terms",
            "n_regression_terms",
            "n_qualitative_terms",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)

# =====================================================
# ARTIKELAUSWAHL
# =====================================================
st.subheader("Artikel auswählen")

max_article_no = int(final_df["article_no"].max())

article_no = st.number_input(
    "Artikelnummer (No.)",
    min_value=1,
    max_value=max_article_no,
    value=1,
    step=1,
)

selected_rows = final_df[final_df["article_no"] == article_no]

if selected_rows.empty:
    st.error("Ungültige Artikelnummer.")
    st.stop()

selected_row = selected_rows.iloc[0]

# =====================================================
# ABSTRACT-DETAILANSICHT
# =====================================================
st.subheader("Ausgewählter Artikel – Detailansicht")

st.markdown(f"""
**No.:** {article_no}
**Authors:** {selected_row['authors']}   
**Year:** {selected_row['year']}  
**Title:** {selected_row['title']}  

**Thematic Group:** {selected_row['thematic_group']}  
**Method Group:** {selected_row['method_group']}  
**Methodological Level:** {selected_row['methodological_level']}  
**Journal Method Tolerance:** {selected_row['journal_method_tolerance']}  

**Purely Descriptive:** {selected_row['purely_descriptive']}  
**Descriptive Dominant:** {selected_row['descriptive_dominant']}  
**Survey Data Used:** {selected_row['survey_data_used']}  

### Method term counts
- Descriptive terms: **{selected_row['n_descriptive_terms']}**
- Regression terms: **{selected_row['n_regression_terms']}**
- Qualitative terms: **{selected_row['n_qualitative_terms']}**
- Total method terms: **{selected_row['n_total_method_terms']}**

### Abstract
{selected_row['text']}
""")




# =====================================================
# STATISTISCHE ÜBERSICHTEN
# =====================================================
st.subheader("Statistische Übersicht")

st.markdown("### Method groups")
st.dataframe(
    frequency_table(final_df["method_group"]),
    use_container_width=True
)

st.markdown("### Methodological level")
st.dataframe(
    frequency_table(final_df["methodological_level"]),
    use_container_width=True
)

st.markdown("### Journal method tolerance")
st.dataframe(
    frequency_table(final_df["journal_method_tolerance"]),
    use_container_width=True
)

st.markdown("### Purely descriptive")
st.dataframe(
    frequency_table(final_df["purely_descriptive"]),
    use_container_width=True
)

st.markdown("### Survey data used")
st.dataframe(
    frequency_table(final_df["survey_data_used"]),
    use_container_width=True
)

st.markdown("### Thematic groups")
st.dataframe(
    frequency_table(final_df["thematic_group"]),
    use_container_width=True
)

# =====================================================
# GESAMTE METHODEN-HÄUFIGKEIT (KERNERGEBNIS!)
# =====================================================
st.subheader("Gesamtanzahl methodischer Begriffe (alle Artikel)")

st.dataframe(
    aggregate_method_counts(final_df),
    use_container_width=True
)



with st.expander(" Methodische Entscheidungsregeln anzeigen"):
    st.markdown("""
### 1. Datengrundlage
- Analysiert werden Abstracts wissenschaftlicher Artikel.
- Abstracts mit weniger als **3 Sätzen** werden ausgeschlossen.
- Alle Texte werden in **lowercase** verarbeitet.

---

### 2. Wortbasierte Methodenidentifikation
- Methoden werden über **vordefinierte Keyword-Listen** identifiziert.
- Gezählt wird, **wie oft** ein Begriff im Abstract vorkommt.
- Die Analyse ist **regelbasiert**, nicht maschinell gelernt.

Folgende Wörter werden als Key-Wörter verwendet: 

Descriptive_statistics: 
        descriptive statistics, descriptive analysis, summary statistics, summary table, descriptive table, 
        frequency table, frequency analysis, mean value, average value, median value, standard deviation, variance
        percentage of, share of, distribution of, we report descriptive

regression_methods:
regression, ordinary least squares, ols, panel regression, fixed effects, random effects, difference-in-differences, instrumental variable, iv regression, we estimate, estimation results, coefficient, standard error, p-value, significant at

modeling_simulation:
structural model, structural equation model, sem, computable general equilibrium, cge, input-output model, system dynamics, simulation model

experimental_methods:
experiment, field experiment, laboratory experiment, randomized controlled trial, natural experiment

qualitative_methods:
interview, interviews, case study, case studies, qualitative analysis, content analysis, document analysis

---

### 3. Deskriptive Statistik
Ein Artikel gilt als **deskriptiv**, wenn:
- mindestens **{DESCRIPTIVE_MIN_HITS}** deskriptive Begriffe vorkommen
- **keine** Regressions-, Modellierungs-, experimentellen oder qualitativen Begriffe vorkommen

Ein Artikel gilt als **deskriptiv-dominant**, wenn:
- mindestens **{DESCRIPTIVE_MIN_HITS}** deskriptive Begriffe vorkommen **und**
- die Anzahl deskriptiver Begriffe **größer ist** als die Anzahl fortgeschrittener Methodenbegriffe

---

### 4. Fortgeschrittene Methoden
Ein Artikel gilt als **„Advanced or model-based“**, sobald mindestens ein Begriff aus einer der folgenden Kategorien vorkommt:
- Regressionsmethoden
- Struktur- oder Simulationsmodelle
- Experimentelle oder quasi-experimentelle Methoden

---

### 5. Qualitative Methoden
Ein Artikel wird als **qualitativ / einfach empirisch** klassifiziert, wenn:
- qualitative Begriffe vorkommen
- keine fortgeschrittenen quantitativen Methoden identifiziert werden

---

### 6. Keine Methodenaussage
Ein Artikel wird als **„No methods stated“** klassifiziert, wenn:
- keinerlei methodenbezogene Begriffe im Abstract identifiziert werden

---

### 7. Methodengruppen
- Wenn **genau eine** Methodenkategorie identifiziert wird → diese Kategorie
- Wenn **mehrere** Methodenkategorien identifiziert werden → „Multiple methods“
- Wenn keine Kategorie eindeutig zutrifft → „Unclear“

---

### 8. Journal Method Tolerance
Die Journal-Eignung wird wie folgt interpretiert:
- **Yes – purely descriptive**  
  → ausschließlich deskriptive Statistik
- **Yes – descriptive dominant**  
  → deskriptive Statistik dominiert gegenüber fortgeschrittenen Methoden
- **No – advanced methods dominate**  
  → fortgeschrittene Methoden sind präsent
- **Unclear**  
  → keine eindeutige Zuordnung möglich

---

### 9. Autoreninformation
- Falls Autorendaten verfügbar sind, werden diese angezeigt.
- Falls keine Autorendaten vorliegen, wird **„Unknown“** gesetzt.

---

### 10. Ziel der Analyse
Ziel ist es zu bewerten, ob ein Journal:
- **einfache deskriptive empirische Arbeiten zulässt**
- oder überwiegend **fortgeschrittene methodische Ansätze erfordert**

Die Ergebnisse dienen einer **systematischen, transparenten Voranalyse** und ersetzen **keine inhaltliche Begutachtung einzelner Artikel**.
""")








