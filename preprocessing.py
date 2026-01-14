import pandas as pd
import re

def clean_abstract(text):
    """
    Entfernt HTML-Tags aus Crossref-Abstracts
    und gibt sauberen Text zurück.
    """
    if not text:
        return ""
    text = re.sub(r"<.*?>", "", text)
    return text.strip()

def build_dataframe(items):
    """
    Baut aus Crossref-Rohdaten ein sauberes DataFrame.
    """
    rows = []

    for i in items:
        rows.append({
            "title": i.get("title", [None])[0],
            "doi": i.get("DOI"),
            "year": i.get("published-print", {}).get("date-parts", [[None]])[0][0],
            "volume": i.get("volume"),
            "abstract": clean_abstract(i.get("abstract"))
        })

    df = pd.DataFrame(rows)

    # zentrale Textspalte für spätere Klassifikation
    df["text"] = df["abstract"].fillna("").str.lower()

    return df