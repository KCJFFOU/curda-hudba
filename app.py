import re
import pandas as pd
import streamlit as st

st.title("Vyhledávání v Händelových operách")

# --------------------------------------------------
# NAČTENÍ DAT
# --------------------------------------------------

df = pd.read_excel("HWV_1_Almira.xlsx")
df.columns = df.columns.str.strip()

WORD_COL = "final_word"

required = {
    "opera",
    "pdf_page",
    "system",
    "word_id",
    WORD_COL
}

missing = required - set(df.columns)

if missing:
    st.error(f"V Excelu chybí sloupce: {missing}")
    st.write("Nalezené sloupce:")
    st.write(df.columns.tolist())
    st.stop()

df = df.dropna(subset=[WORD_COL]).copy()
df[WORD_COL] = df[WORD_COL].astype(str)

# --------------------------------------------------
# VYHLEDÁVÁNÍ
# --------------------------------------------------

query = st.text_input(
    "Hledaný výraz",
    placeholder="např. osman, lieb*, *heit, ge*en"
)

st.caption(
    "Hledání nerozlišuje velká a malá písmena. "
    "Znak * nahrazuje libovolný počet znaků. "
    "Bez hvězdičky se hledá celé slovo."
)

# --------------------------------------------------
# KONTEXT ± 5 SLOV
# --------------------------------------------------

def make_context(dataframe, row_index, window=5):
    """
    Vrátí 5 slov před hledaným výrazem,
    hledané slovo a 5 slov za ním.
    Kontext zůstává uvnitř stejného systému.
    """

    row = dataframe.loc[row_index]

    same_system = dataframe[
        (dataframe["opera"] == row["opera"]) &
        (dataframe["pdf_page"] == row["pdf_page"]) &
        (dataframe["system"] == row["system"])
    ].sort_values("word_id")

    positions = same_system.index.tolist()

    try:
        pos = positions.index(row_index)
    except ValueError:
        return "", row[WORD_COL], ""

    left_start = max(0, pos - window)
    right_end = min(len(positions), pos + window + 1)

    left_indices = positions[left_start:pos]
    right_indices = positions[pos + 1:right_end]

    left_context = " ".join(
        dataframe.loc[left_indices, WORD_COL].astype(str)
    )

    right_context = " ".join(
        dataframe.loc[right_indices, WORD_COL].astype(str)
    )

    return left_context, row[WORD_COL], right_context


# --------------------------------------------------
# VÝSLEDKY
# --------------------------------------------------

if query:

    pattern = "^" + re.escape(query.strip()).replace(r"\*", ".*") + "$"

    mask = df[WORD_COL].str.match(
        pattern,
        case=False,
        na=False
    )

    matched_indices = df.index[mask]

    rows = []

    for idx in matched_indices:

        left, match, right = make_context(
            df,
            idx,
            window=5
        )

        row = df.loc[idx]

        rows.append({
            "opera": row["opera"],
            "pdf_page": row["pdf_page"],
            "system": row["system"],
            "word_id": row["word_id"],
            "left_context": left,
            "match": match,
            "right_context": right
        })

    results = pd.DataFrame(rows)

    if not results.empty:
        results = results.sort_values(
            ["opera", "pdf_page", "system", "word_id"]
        ).reset_index(drop=True)

    st.success(f"Nalezeno {len(results)} výskytů.")

    st.dataframe(
        results,
        use_container_width=True,
        hide_index=True,
        column_config={
            "opera": "Opera",
            "pdf_page": "PDF strana",
            "system": "Systém",
            "word_id": "Pozice",
            "left_context": "5 slov vlevo",
            "match": "Hledaný výraz",
            "right_context": "5 slov vpravo",
        }
    )
