import re
import pandas as pd
import streamlit as st

st.title("Vyhledávání v libretu – Almira")

df = pd.read_excel("ALMIRA-VSTUP-DO-APKY.xlsx")
df.columns = df.columns.str.strip()

query = st.text_input(
    "Hledaný výraz",
    placeholder="např. osman, uč*, *tel, os*an"
)

st.caption(
    "Hledání nerozlišuje velká a malá písmena. "
    "Znak * nahrazuje libovolný počet znaků. "
    "Bez hvězdičky se hledá celé slovo."
)

if query:
    df["word_id"] = df.groupby(["pdf_page", "system"]).cumcount() + 1

    system_text = (
        df.groupby(["pdf_page", "system"])["word_norm"]
        .apply(lambda x: " ".join(x.astype(str)))
        .reset_index(name="context")
    )

    query_clean = query.strip()
    pattern = "^" + re.escape(query_clean).replace(r"\*", ".*") + "$"

    mask = df["word_norm"].astype(str).str.match(
        pattern,
        case=False,
        na=False
    )

    results = df.loc[
        mask,
        ["pdf_page", "system", "word_id", "word_norm"]
    ]

    results = results.merge(
        system_text,
        on=["pdf_page", "system"],
        how="left"
    )

    results = results.sort_values(
        ["pdf_page", "system", "word_id"]
    ).reset_index(drop=True)

    st.success(f"Nalezeno {len(results)} výskytů.")

    st.dataframe(
        results,
        use_container_width=True,
        hide_index=True
    )
