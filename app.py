from pathlib import Path
import hashlib
import math
import re

import numpy as np
import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parent / 'handel_operas_all.csv'
# Unicode letters, including accented letters; internal apostrophes and hyphens.
TOKEN = re.compile(r"[^\W\d_]+(?:['’\-‐‑][^\W\d_]+)*", re.UNICODE)
WINDOW = 5
COLS = ['opera', 'pdf_page', 'system', 'position', 'left_context', 'match', 'right_context']
LABELS = {'opera':'Opera / verze', 'pdf_page':'Strana PDF', 'system':'Systém',
          'position':'Pozice', 'left_context':'5 slov nalevo', 'match':'Hledaný výraz',
          'right_context':'5 slov napravo'}


def opera_key(opera):
    m = re.match(r'HWV_(\d+)([a-z]*)_', opera)
    return (int(m[1]), m[2], opera) if m else (9999, '', opera)


def opera_label(opera):
    m = re.match(r'HWV_(\d+[a-z]*)_(.*)', opera)
    return f'{m[2].replace("_", " ")} (HWV {m[1]})' if m else opera


def opera_group(opera):
    m = re.match(r'HWV_(\d+)[a-z]*_(.*)', opera)
    return f'{m[2].replace("_", " ")} (HWV {m[1]})' if m else opera


@st.cache_data(show_spinner=False)
def load_corpus(path, version):
    raw = pd.read_csv(path, keep_default_na=False)
    raw.columns = raw.columns.str.strip()
    required = {'opera', 'pdf_page', 'system', 'word_id', 'final_word', 'ocr_confidence'}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError('Chybějící sloupce: ' + ', '.join(sorted(missing)))
    for c in ['pdf_page', 'system', 'word_id']:
        raw[c] = pd.to_numeric(raw[c], errors='coerce').astype('Int64')
    raw['ocr_confidence'] = pd.to_numeric(raw['ocr_confidence'], errors='coerce')
    operas = sorted(raw['opera'].unique(), key=opera_key)
    raw['_rank'] = raw['opera'].map({o:i for i,o in enumerate(operas)})
    raw = raw.sort_values(['_rank', 'pdf_page', 'system', 'word_id'], kind='stable').reset_index(drop=True)
    # Establish boundaries before tokenisation. Unknown system: context only within its OCR row.
    valid = raw['system'].notna() & raw['pdf_page'].notna()
    same = valid & valid.shift(fill_value=False)
    for c in ['opera', 'pdf_page', 'system']:
        same &= raw[c].eq(raw[c].shift()).fillna(False)
    raw['_group'] = (~same).cumsum()
    # Every lexical candidate retains its original source address and within-row index.
    raw['_tokens'] = raw['final_word'].astype(str).map(TOKEN.findall)
    raw['_n'] = raw['_tokens'].str.len()
    df = raw.loc[raw['_n'].gt(0), ['opera','pdf_page','system','word_id','ocr_confidence','_group','_tokens','_n']].copy()
    df['_row'] = df.index
    df = df.explode('_tokens', ignore_index=True).rename(columns={'_tokens':'token'})
    df['_sub'] = df.groupby('_row', sort=False).cumcount()+1
    # Position is the 1-based lexical token order within a PDF page and system.
    # Keep word_id and _sub internally for traceability. Unknown systems have no position.
    df['position'] = (df.groupby('_group', sort=False).cumcount() + 1).astype('Int64')
    df.loc[df['system'].isna() | df['pdf_page'].isna(), 'position'] = pd.NA
    # Boundaries within the token array, calculated once.
    groups = df['_group'].to_numpy()
    starts = np.flatnonzero(np.r_[True, groups[1:] != groups[:-1]]) if len(groups) else np.array([], dtype=int)
    ends = np.r_[starts[1:], len(df)] if len(starts) else starts
    df['_start'] = np.repeat(starts, ends-starts)
    df['_end'] = np.repeat(ends, ends-starts)
    return df, operas, len(raw)


def search_mask(df, query, selected, min_conf):
    pattern = re.escape(query.strip().replace('’', "'")).replace(r'\*', '.*').replace(r'\?', '.')
    mask = df['token'].str.replace('’', "'", regex=False).str.fullmatch(pattern, case=False, na=False)
    if selected:
        mask &= df['opera'].isin(selected)
    if min_conf > 0:
        mask &= df['ocr_confidence'].ge(min_conf)
    return mask


def concordance(df, positions):
    positions = np.asarray(positions, dtype=int)
    result = df.iloc[positions][['opera','pdf_page','system','position','token']].copy()
    words = df['token'].to_numpy()
    starts = df['_start'].to_numpy()[positions]
    ends = df['_end'].to_numpy()[positions]
    result['left_context'] = [' '.join(words[max(s,p-WINDOW):p]) for p,s in zip(positions,starts)]
    result['right_context'] = [' '.join(words[p+1:min(e,p+WINDOW+1)]) for p,e in zip(positions,ends)]
    result = result.rename(columns={'token':'match'})
    result['opera'] = result['opera'].map(opera_label)
    return result[COLS].reset_index(drop=True)


def frequency_table(df, mask, operas):
    counts = df.loc[mask].groupby('opera').size().reindex(operas, fill_value=0)
    stats = pd.DataFrame({'opera': [opera_group(o) for o in operas], 'hits': counts.to_numpy()})
    return stats.groupby('opera', sort=False, as_index=False)['hits'].sum().rename(columns={'opera':'Opera','hits':'Výskyty'})


@st.cache_data(show_spinner=False, max_entries=3)
def export_results(path, version, query, selected, min_conf):
    df, _, _ = load_corpus(path, version)
    mask = search_mask(df, query, selected, min_conf)
    result = concordance(df, np.flatnonzero(mask.to_numpy()))
    return result.rename(columns=LABELS).to_csv(index=False).encode('utf-8-sig')


def main():
    st.set_page_config(page_title='Händelovy opery | Korpusový vyhledávač', page_icon='🎼', layout='wide')
    st.title('Händelovy opery')
    st.caption('Konkordanční vyhledávač textu extrahovaného z operních partitur')
    try:
        version = DATA.stat().st_mtime_ns
        with st.spinner('Načítám korpus…'):
            df, operas, raw_count = load_corpus(str(DATA), version)
    except (OSError, ValueError, pd.errors.ParserError) as e:
        st.error(f'Korpus nelze načíst: {e}')
        st.stop()
    a,b = st.columns(2)
    a.metric('Opery', len({opera_group(o) for o in operas}))
    b.metric('Datové celky', len(operas))
    with st.sidebar:
        st.header('Nastavení vyhledávání')
        selected = st.multiselect('Opery a verze', operas, format_func=opera_label, help='Prázdný výběr znamená celý korpus.')
        min_conf = st.slider('Minimální jistota OCR', 0.0, 1.0, 0.0, 0.05, help='0 = bez filtru. Filtr se týká hledaného výrazu; kontext zůstává nefiltrovaný.')
    with st.expander('Jak číst výsledky'):
        st.write('Konkordance vycházejí z OCR, nikoli z ručně ověřeného libreta. Víceslovné OCR záznamy jsou rozděleny na úseky písmen; vnitřní apostrofy a spojovníky zůstávají součástí výrazu. Interpunkce a samostatná čísla se nezapočítávají. Chybnou segmentaci OCR nelze tímto postupem vždy napravit. Korpus obsahuje také nezpívaný text.')
        st.write('Pozice je pořadí výrazu v rámci notového systému na dané straně PDF, počítané od 1 po tokenizaci. Při změně systému nebo strany se číslování obnoví. Pozice vychází z pořadí OCR, nikoli z ručně ověřeného pořadí zpívaných slov. Pokud systém není znám, pozice se neuvádí. Původní word_id a pořadí v OCR záznamu zůstávají interně zachovány. Kontext má nejvýše pět výrazů na každé straně v rámci téhož notového systému a strany PDF. Pokud systém není znám, kontext je omezen na původní OCR záznam. Číslo strany odpovídá sloupci pdf_page, nikoli tištěné stránce partitury.')
        st.write('Absolutní frekvence počítají nalezené výrazy; verze téže opery se sčítají v rámci výběru a nejsou deduplikovány. Žádné relativní frekvence se nepočítají.')
    query = st.text_input('Hledaný výraz', placeholder='např. amore, amor*, *mente, dol?r').strip()
    st.caption('Bez rozlišení velikosti písmen. * = libovolný počet znaků, ? = právě jeden znak. Hledá se celý výraz; okrajová interpunkce je při tokenizaci odstraněna.')
    if not query:
        st.info('Zadejte hledaný výraz. Pokud není vybrána žádná opera, prohledává se celý korpus.')
        with st.expander('Inventář korpusu'):
            st.dataframe(pd.DataFrame({'Opera / verze':[opera_label(o) for o in operas]}), hide_index=True, use_container_width=True)
        return
    scope = selected or operas
    mask = search_mask(df, query, selected, min_conf)
    positions = np.flatnonzero(mask.to_numpy())
    stats = frequency_table(df, mask, scope)
    a,b = st.columns(2)
    a.metric('Výskyty', len(positions))
    b.metric('Opery s výskytem', f"{int(stats['Výskyty'].gt(0).sum())} / {len(stats)}")
    tab1,tab2,tab3 = st.tabs(['Konkordance','Absolutní frekvence podle oper','Nalezené tvary'])
    with tab1:
        if not len(positions):
            st.info('Nenalezen žádný výskyt. Zkuste wildcard nebo jiný tvar slova.')
        else:
            limit = st.selectbox('Výsledků na stránku', [50,100,250,500], index=1)
            pages = math.ceil(len(positions)/limit)
            key = hashlib.sha256(repr((query, selected, min_conf, limit, version)).encode()).hexdigest()[:16]
            page = st.number_input('Stránka výsledků', min_value=1,max_value=pages,value=1,step=1,key='page_'+key)
            lo = (page-1)*limit
            res = concordance(df, positions[lo:lo+limit])
            st.caption(f'Zobrazeno {lo+1}–{min(lo+limit,len(positions))} z {len(positions)} výskytů. Kontext je omezen hranicemi systému.')
            st.dataframe(res, hide_index=True, use_container_width=True, column_config={
                **LABELS, 'left_context':st.column_config.TextColumn(LABELS['left_context'],width='medium'),
                'match':st.column_config.TextColumn(LABELS['match'],width='small'),
                'right_context':st.column_config.TextColumn(LABELS['right_context'],width='medium')})
            export_key = (query, tuple(selected), min_conf, version)
            if st.button('Připravit CSV všech konkordancí'):
                with st.spinner('Připravuji export…'):
                    st.session_state['export_data'] = export_results(str(DATA),version,query,tuple(selected),min_conf)
                    st.session_state['export_key'] = export_key
            if st.session_state.get('export_key') == export_key:
                st.download_button('Stáhnout všechny konkordance (CSV)',st.session_state['export_data'],'handel_konkordance.csv','text/csv')
    with tab2:
        st.caption('Absolutní počty nalezených výrazů. Vybrané verze stejné opery se sčítají; shodné pasáže nejsou deduplikovány.')
        st.bar_chart(stats.set_index('Opera')['Výskyty'])
        st.dataframe(stats,hide_index=True,use_container_width=True)
        st.download_button('Stáhnout frekvence (CSV)',stats.to_csv(index=False).encode('utf-8-sig'),'handel_frekvence.csv','text/csv')
    with tab3:
        forms = df.loc[mask,'token'].value_counts().rename_axis('Tvar').reset_index(name='Výskyty')
        st.dataframe(forms,hide_index=True,use_container_width=True)
        st.download_button('Stáhnout nalezené tvary (CSV)',forms.to_csv(index=False).encode('utf-8-sig'),'handel_tvary.csv','text/csv')


if __name__ == '__main__':
    main()
