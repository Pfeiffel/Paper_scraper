import pandas as pd
import re

# ============================================================
# PARAMETER
# ============================================================

# Mindestanzahl an deskriptiven Treffern, damit ein Paper
# als "echte" deskriptive Analyse gilt
DESCRIPTIVE_MIN_HITS = 1


# ============================================================
# KEYWORDS FÜR METHODEN
# ============================================================

METHOD_KEYWORDS = {
    "descriptive_statistics": [
        "descriptive statistics",
        "descriptive analysis",
        "summary statistics",
        "summary table",
        "descriptive table",
        "frequency table",
        "frequency analysis",
        "mean value",
        "average value",
        "median value",
        "standard deviation",
        "variance",
        "percentage of",
        "share of",
        "distribution of",
        "we report descriptive",
    ],

    "regression_methods": [
        "regression",
        "ordinary least squares",
        "ols",
        "panel regression",
        "fixed effects",
        "random effects",
        "difference-in-differences",
        "instrumental variable",
        "iv regression",
        "we estimate",
        "estimation results",
        "coefficient",
        "standard error",
        "p-value",
        "significant at",
    ],

    "modeling_simulation": [
        "structural model",
        "structural equation model",
        "sem",
        "computable general equilibrium",
        "cge",
        "input-output model",
        "system dynamics",
        "simulation model",
    ],

    "experimental_methods": [
        "experiment",
        "field experiment",
        "laboratory experiment",
        "randomized controlled trial",
        "natural experiment",
    ],

    "qualitative_methods": [
        "interview",
        "interviews",
        "case study",
        "case studies",
        "qualitative analysis",
        "content analysis",
        "document analysis",
    ],
}

# ============================================================
# KEYWORDS FÜR ZUSATZMERKMALE
# ============================================================

SURVEY_KEYWORDS = [
    "survey",
    "questionnaire",
    "survey data",
    "respondents",
    "sample of respondents",
]

THEME_KEYWORDS = {
    "Material and energy flows (MFA / IO)": [
        "material flow analysis",
        "mfa",
        "input-output",
        "io analysis",
        "energy flow",
        "economy-wide flow",
    ],
    "Life cycle assessment and environmental impacts (LCA)": [
        "life cycle assessment",
        "lca",
        "carbon footprint",
        "water footprint",
        "environmental impact",
    ],
    "Circular economy and industrial systems": [
        "circular economy",
        "industrial symbiosis",
        "recycling",
        "waste management",
        "resource efficiency",
    ],
    "Sustainability, policy, and socio-economic aspects": [
        "policy",
        "governance",
        "sustainability transition",
        "consumer behavior",
        "socio-economic",
    ],
}


# ============================================================
# ROBUSTHEIT: AUTOREN-SPALTE SICHERSTELLEN
# ============================================================

def ensure_authors_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Stellt sicher, dass eine 'authors'-Spalte existiert.
    Falls keine Autor-Information vorhanden ist,
    wird 'Unknown' gesetzt.
    """
    if "authors" not in df.columns:
        if "author" in df.columns:
            df["authors"] = df["author"]
        else:
            df["authors"] = "Unknown"
    return df


# ============================================================
# BASIS-HILFSFUNKTIONEN
# ============================================================

def uses_survey(text: str) -> bool:
    """Prüft, ob Survey-bezogene Begriffe im Text vorkommen."""
    return any(k in text for k in SURVEY_KEYWORDS)


def classify_theme(text: str) -> str:
    """Ordnet den Text einer thematischen Kategorie zu."""
    scores = {
        theme: sum(text.count(k) for k in keys)
        for theme, keys in THEME_KEYWORDS.items()
    }
    return max(scores, key=scores.get) if max(scores.values()) > 0 else "Unclear"


def count_sentences(text: str) -> int:
    """Zählt grob die Anzahl der Sätze im Text."""
    if not isinstance(text, str):
        return 0
    sentences = re.split(r"[.!?]+", text)
    return len([s for s in sentences if s.strip()])


# ============================================================
# METHODENLOGIK
# ============================================================

def no_method_detected(row) -> bool:
    """Prüft, ob keine Methodenbegriffe gefunden wurden."""
    return (
        row["descriptive_statistics_hits"]
        + row["regression_methods_hits"]
        + row["modeling_simulation_hits"]
        + row["experimental_methods_hits"]
        + row["qualitative_methods_hits"]
    ) == 0


def is_purely_descriptive(row) -> bool:
    """Rein deskriptive Papers (ohne andere Methoden)."""
    return (
        row["descriptive_statistics_hits"] >= DESCRIPTIVE_MIN_HITS
        and row["regression_methods_hits"] == 0
        and row["modeling_simulation_hits"] == 0
        and row["experimental_methods_hits"] == 0
        and row["qualitative_methods_hits"] == 0
    )


def is_descriptive_dominant(row) -> bool:
    """Deskriptive Statistik dominiert gegenüber fortgeschrittenen Methoden."""
    descriptive = row["descriptive_statistics_hits"]
    advanced = (
        row["regression_methods_hits"]
        + row["modeling_simulation_hits"]
        + row["experimental_methods_hits"]
    )
    return descriptive >= DESCRIPTIVE_MIN_HITS and descriptive > advanced


def classify_methodological_level(row) -> str:
    """Hauptklassifikation des methodischen Niveaus."""
    if no_method_detected(row):
        return "No methods stated"

    if (
        row["regression_methods_hits"] > 0
        or row["modeling_simulation_hits"] > 0
        or row["experimental_methods_hits"] > 0
    ):
        return "Advanced or model-based"

    if is_purely_descriptive(row):
        return "Purely descriptive"

    if row["qualitative_methods_hits"] > 0:
        return "Qualitative / simple empirical"

    return "Mixed / unclear methods"


def classify_method_group(row) -> str:
    """Grobe Gruppierung der Methoden."""
    groups = []

    if row["descriptive_statistics_hits"] >= DESCRIPTIVE_MIN_HITS:
        groups.append("Descriptive statistics")
    if row["regression_methods_hits"] > 0:
        groups.append("Regression-based econometric analysis")
    if row["modeling_simulation_hits"] > 0:
        groups.append("Structural or simulation modeling")
    if row["experimental_methods_hits"] > 0:
        groups.append("Experimental or quasi-experimental methods")
    if row["qualitative_methods_hits"] > 0:
        groups.append("Qualitative methods")

    if len(groups) == 1:
        return groups[0]
    if len(groups) > 1:
        return "Multiple methods"
    return "Unclear"


def journal_method_tolerance(row) -> str:
    """
    Journal-spezifische Interpretation:
    Lässt das Journal einfache Methoden zu?
    """
    if is_purely_descriptive(row):
        return "Yes – purely descriptive"
    if is_descriptive_dominant(row):
        return "Yes – descriptive dominant"
    if row["methodological_level"] == "Advanced or model-based":
        return "No – advanced methods dominate"
    return "Unclear"


# ============================================================
# METHODENZÄHLUNGEN
# ============================================================

def add_method_count_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Explizite Zählvariablen pro Methodenkategorie."""
    df["n_descriptive_terms"] = df["descriptive_statistics_hits"]
    df["n_regression_terms"] = df["regression_methods_hits"]
    df["n_modeling_terms"] = df["modeling_simulation_hits"]
    df["n_experimental_terms"] = df["experimental_methods_hits"]
    df["n_qualitative_terms"] = df["qualitative_methods_hits"]

    df["n_total_method_terms"] = (
        df["n_descriptive_terms"]
        + df["n_regression_terms"]
        + df["n_modeling_terms"]
        + df["n_experimental_terms"]
        + df["n_qualitative_terms"]
    )
    return df


# ============================================================
# HAUPTPIPELINE
# ============================================================

def run_method_classification(df: pd.DataFrame) -> pd.DataFrame:
    """
    Führt die komplette Methoden- und Themenklassifikation durch.
    Erwartet:
    - Spalte 'text' (lowercase)
    """

    # Robustheit: Autoren sicherstellen
    df = ensure_authors_column(df)

    # Keyword-Zählung
    for method, keywords in METHOD_KEYWORDS.items():
        df[f"{method}_hits"] = df["text"].apply(
            lambda t: sum(t.count(k) for k in keywords)
        )

    # Klassifikationen
    df["purely_descriptive"] = df.apply(is_purely_descriptive, axis=1)
    df["descriptive_dominant"] = df.apply(is_descriptive_dominant, axis=1)
    df["methodological_level"] = df.apply(classify_methodological_level, axis=1)
    df["method_group"] = df.apply(classify_method_group, axis=1)

    # Zusatzinfos
    df["survey_data_used"] = df["text"].apply(uses_survey)
    df["thematic_group"] = df["text"].apply(classify_theme)
    df["journal_method_tolerance"] = df.apply(journal_method_tolerance, axis=1)
    df["sentence_count"] = df["text"].apply(count_sentences)

    # Zählvariablen
    df = add_method_count_columns(df)

    return df


# ============================================================
# FINALER OUTPUT
# ============================================================

def build_final_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Baut den finalen Analyse-DataFrame für die App.
    """
    return df[
        [
            "authors",
            "title",
            "year",
            "volume",
            "thematic_group",
            "methodological_level",
            "method_group",
            "purely_descriptive",
            "descriptive_dominant",
            "journal_method_tolerance",

            "n_descriptive_terms",
            "n_regression_terms",
            "n_modeling_terms",
            "n_experimental_terms",
            "n_qualitative_terms",
            "n_total_method_terms",

            "survey_data_used",
            "sentence_count",
            "text",
        ]
    ]


# ============================================================
# DESKRIPTIVE TABELLEN
# ============================================================

def frequency_table(series: pd.Series) -> pd.DataFrame:
    """Einfache Häufigkeitstabelle."""
    counts = series.value_counts(dropna=False)
    percents = round(100 * counts / counts.sum(), 1)

    return (
        pd.DataFrame({"count": counts, "percent": percents})
        .rename_axis(series.name)
    )


def aggregate_method_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Gesamtanzahl der Methodenterme über alle Artikel."""
    return pd.DataFrame({
        "method_type": [
            "Descriptive statistics",
            "Regression methods",
            "Modeling / simulation",
            "Experimental methods",
            "Qualitative methods",
        ],
        "total_mentions": [
            df["n_descriptive_terms"].sum(),
            df["n_regression_terms"].sum(),
            df["n_modeling_terms"].sum(),
            df["n_experimental_terms"].sum(),
            df["n_qualitative_terms"].sum(),
        ],
    })