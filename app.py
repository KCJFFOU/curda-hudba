import re
import pandas as pd
import streamlit as st

st.title("Vyhledávání v libretu – Almira")

df = pd.read_excel("ALMIRA-VSTUP-DO-APKY.xlsx")
df.columns = df.columns.str.strip()

WORD_COL = "final_word"

required = {"pdf_page", "system", WORD_COL}
missing = required - set(df.columns)

if missing:
    st.error(f"V Excelu chybí sloupce: {missing}")
    st.write("Nalezené sloupce:")
    st.write(df.columns.tolist())
    st.stop()

df = df.dropna(subset=[WORD_COL]).copy()
df[WORD_COL] = df[WORD_COL].astype(str)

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
        df.groupby(["pdf_page", "system"])[WORD_COL]
        .apply(lambda x: " ".join(x.tolist()))
        .reset_index(name="context")
    )

    pattern = "^" + re.escape(query.strip()).replace(r"\*", ".*") + "$"

    mask = df[WORD_COL].str.match(
        pattern,
        case=False,
        na=False
    )

    results = df.loc[
        mask,
        ["pdf_page", "system", "word_id", WORD_COL]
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
