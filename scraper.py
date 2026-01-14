import requests
import pandas as pd
import re
import time


# =====================================================
# HILFSFUNKTION: ABSTRACT BEREINIGEN
# =====================================================
def clean_abstract(text):
    """
    Entfernt XML/HTML-Tags aus Crossref-Abstracts
    """
    if text is None:
        return ""
    text = re.sub("<.*?>", "", text)
    return text.replace("\n", " ").strip()


# =====================================================
# HAUPTFUNKTION: JOURNAL-ARTIKEL LADEN
# =====================================================
def fetch_journal_articles(journal_name):
    """
    Holt alle Journal-Artikel eines beliebigen Journals
    über die Crossref-API.

    Parameter
    ----------
    journal_name : str
        Exakter Journal-Name (container-title bei Crossref)

    Rückgabe
    --------
    pandas.DataFrame
    """

    url = "https://api.crossref.org/works"
    cursor = "*"
    articles = []

    while True:
        params = {
            "filter": f"container-title:{journal_name},type:journal-article",
            "rows": 200,
            "cursor": cursor,
        }

        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        items = data["message"]["items"]
        if not items:
            break

        for item in items:
            articles.append(
                {
                    "title": item["title"][0] if item.get("title") else "",
                    "doi": item.get("DOI"),
                    "abstract": clean_abstract(item.get("abstract")),
                    "year": (
                        item.get("published-print", {})
                            .get("date-parts", [[None]])[0][0]
                        or
                        item.get("published-online", {})
                            .get("date-parts", [[None]])[0][0]
                    ),
                    "volume": item.get("volume"),
                    "journal": journal_name,
                }
            )

        cursor = data["message"].get("next-cursor")
        if not cursor:
            break

        time.sleep(1)  # API-freundlich bleiben

    # =================================================
    # DATAFRAME ERZEUGEN
    # =================================================
    df = pd.DataFrame(articles)

    if df.empty:
        return df

    # =================================================
    # TEXTFELD FÜR NLP / KLASSIFIKATION
    # =================================================
    df["text"] = (
        df["title"].fillna("") + " " +
        df["abstract"].fillna("")
    ).str.lower()

    return df