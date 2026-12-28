from pathlib import Path
import hashlib
import math
import numpy as np
import pandas as pd
import streamlit as st

from correction_engine import (
    ORIGINAL, LABELS, check_release, read_raw, apply_profile, build_tokens,
    sha, opera_label, opera_group, profile_slug, profile_label, search_mask,
    concordance, frequency_table, compare_frequencies, context_comparison,
)

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'handel_operas_all.csv'


@st.cache_data(show_spinner=False, max_entries=2)
def load_corpus(path, baseline_sha, profile, manifest_sha):
    # Both original and experimental cache entries are content/version keyed.
    if sha(path) != baseline_sha:
        raise ValueError('Korpus se od ověření změnil. Obnovte aplikaci.')
    raw = read_raw(path)
    if any(profile):
        manifest, live_sha = check_release(path)
        if live_sha != manifest_sha:
            raise ValueError('Korekční manifest se od ověření změnil. Obnovte aplikaci.')
        raw, stats = apply_profile(raw, Path(path).parent, profile, manifest)
    else:
        stats = dict(segmentation=0, character=0, order_proposals=0, order_changed_positions=0)
    df, operas, raw_count = build_tokens(raw)
    return df, operas, raw_count, stats


def marked_export(df, profile, baseline_sha, manifest_sha):
    out = df.copy()
    out['profile'] = profile_slug(profile)
    out['baseline_sha256'] = baseline_sha
    out['release_manifest_sha256'] = manifest_sha if any(profile) else ''
    return out.rename(columns=LABELS).to_csv(index=False).encode('utf-8-sig')


@st.cache_data(show_spinner=False, max_entries=3)
def export_results(path, baseline_sha, profile, manifest_sha, query, selected, min_conf):
    df, _, _, _ = load_corpus(path, baseline_sha, profile, manifest_sha)
    mask = search_mask(df, query, selected, min_conf)
    return marked_export(concordance(df, np.flatnonzero(mask.to_numpy())), profile, baseline_sha, manifest_sha)


def comparison_export(table, profile, baseline_sha, manifest_sha):
    out = table.copy()
    out['profile_original'] = profile_slug(ORIGINAL)
    out['profile_active'] = profile_slug(profile)
    out['baseline_sha256'] = baseline_sha
    out['release_manifest_sha256'] = manifest_sha
    return out.rename(columns=LABELS).to_csv(index=False).encode('utf-8-sig')


def fmt_num(v):
    return '—' if v is None or pd.isna(v) else f'{v:.2f}'.replace('.', ',')


def show_diagnostics(manifest, selected, release_ok):
    if not release_ok:
        return
    with st.expander('Diagnostika zarovnání s librety'):
        p = pd.read_csv(ROOT / 'prehled_oper.csv')
        if selected:
            p = p[p.opera.isin(selected)]
        total = int(p.ocr_rows.sum())
        local = int(p.localised_rows.sum())
        a,b = st.columns(2)
        a.metric('OCR záznamy ve výběru', f'{total:,}'.replace(',', ' '))
        b.metric('Lokalizované záznamy', f'{100*local/total:.1f} %' if total else '—')
        st.caption('Pokrytí lokalizací není přesnost OCR. Počty návrhů v této tabulce pocházejí z původní diagnostiky před vyloučením vícenásobných shod a zamítnutých návrhů a před doplněním již ověřeného pilotu.')
        cols = {'opera':'Opera / verze','localised_row_pct':'Lokalizované záznamy (%)',
                'segmentation_candidate':'Segmentační návrhy','character_candidate':'Znakové návrhy',
                'order_candidates':'Návrhy pořadí','reference_note':'Omezení libreta'}
        d = p[list(cols)].copy()
        d['opera'] = d.opera.map(opera_label)
        st.dataframe(d.rename(columns=cols), hide_index=True, use_container_width=True)


def main():
    st.set_page_config(page_title='Händelovy opery | Korpusový vyhledávač', page_icon='🎼', layout='wide')
    st.title('Händelovy opery')
    st.caption('Konkordanční vyhledávač textu extrahovaného z operních partitur')
    try:
        baseline_sha=sha(DATA)
    except OSError as e:
        st.error(f'Korpus nelze načíst: {e}')
        st.stop()
    try:
        manifest, manifest_sha=check_release(DATA)
        release_ok=True
        release_error=''
    except (OSError,ValueError,KeyError,TypeError) as e:
        manifest={};manifest_sha='';release_ok=False;release_error=str(e)

    with st.sidebar:
        st.header('Nastavení vyhledávání')
        mode=st.radio('Verze korpusu',
            ['Původní OCR','OCR + libreto (experimentální)'] if release_ok else ['Původní OCR'],
            index=0, key='corpus_mode' if release_ok else 'original_only')
        experiment=mode!='Původní OCR'
        seg=st.checkbox('Korekce segmentace slov',value=True,disabled=not experiment,
                        help='Návrhy s jedním místem v referenčním okně a dříve schválené segmentace Giulio Cesare. Zachovávají normalizovaná písmena, povrchová diakritika a interpunkce se mohou lišit.')
        order=st.checkbox('Korekce pořadí OCR bloků',value=True,disabled=not experiment,
                          help='Přeskupuje existující záznamy pouze ve stejném notovém systému a na stejné straně PDF.')
        chars=st.checkbox('Korekce znaků – riziková vrstva',value=False,disabled=not experiment,
                          help='Jednopísmenné návrhy podle libreta, mohou měnit historické nebo skutečně zpívané znění.')
        profile=(bool(seg),bool(order),bool(chars)) if experiment else ORIGINAL
        if not release_ok:
            st.warning('Korekční vrstva není dostupná. Původní OCR zůstává použitelné.')
            with st.expander('Důvod'):st.code(release_error,language=None)
        elif experiment and any(profile):
            L=manifest['layers']
            st.caption('Zásahy dostupné v celém korpusu (včetně dříve ověřeného pilotu):')
            if profile[0]:st.write(f'**Segmentace:** {L["segmentation"]:,}'.replace(',',' '))
            if profile[1]:st.write(f'**Pořadí:** {L["order_proposals"]:,} řetězců, {L["order_changed_positions"]:,} přesunů'.replace(',',' '))
            if profile[2]:st.write(f'**Znaky:** {L["character"]:,}'.replace(',',' '))
        elif experiment:
            st.info('Žádná korekce není aktivní; používá se původní OCR.')

    try:
        with st.spinner('Načítám zvolenou vrstvu korpusu…'):
            df,operas,raw_count,stats=load_corpus(str(DATA),baseline_sha,profile,manifest_sha if any(profile) else '')
    except (OSError,ValueError,KeyError,pd.errors.ParserError) as e:
        st.error(f'Zvolený profil nelze bezpečně načíst: {e}. Vyberte původní OCR.')
        st.stop()
    with st.sidebar:
        selected=st.multiselect('Opery a verze',operas,format_func=opera_label,help='Prázdný výběr znamená celý korpus.')
        min_conf=st.slider('Minimální jistota OCR',0.0,1.0,0.0,0.05,
                           help='Filtr se týká hledaného výrazu; kontext zůstává nefiltrovaný. Jde vždy o původní confidence, nikoli jistotu korekce.')
    if any(profile):
        st.warning('Experimentální profil: korekce podle libreta, nikoli ověřený přepis partitury. Původní CSV se nemění.')
    st.caption('Aktivní profil: '+profile_label(profile))
    a,b,c=st.columns(3)
    a.metric('Opery',len({opera_group(o) for o in operas}))
    b.metric('Datové celky',len(operas))
    c.metric('Kandidáti slovních tokenů',f'{len(df):,}'.replace(',',' '))
    with st.expander('Jak číst výsledky'):
        st.write('Konkordance vycházejí z OCR, případně z experimentálních návrhů podle libreta. Libreto není přesný přepis partitury: může se lišit redakcí, opakováním a zpívaným textem. Segmentační vrstva zachovává normalizovaná písmena, může však změnit povrchovou diakritiku, psaní velkých písmen nebo interpunkci. Znakové korekce jsou záměrně ve výchozím stavu vypnuté. Známé zamítnuté návrhy z předchozího pilotu se neuplatňují; dříve schválené opravy mají přednost před neověřenými návrhy. Za označením „pilot“ stojí dřívější vizuální kontrola.')
        st.write('Pozice je pořadí výrazu v rámci systému na straně PDF v aktivním profilu. Původní word_id, aktivní word_id a logický zdrojový řádek CSV umožňují dohledat původní záznam. Kontext obsahuje nejvýše pět výrazů na každé straně v témže systému; při neznámém systému je omezen na OCR záznam. Zásah v záznamu označuje změnu záznamu, v němž byl nalezen výraz, nikoli případnou korekci jeho sousedů.')
        st.write('Absolutní frekvence sčítají vybrané verze téže opery a nededuplikují opakování. V porovnání profilů je relativní změna počítána jako (nový počet − původní počet) / původní počet × 100 %. Při nulovém původním počtu není procentní změna definována. Normalizace na 10 000 kandidátů používá tokeny zvolených oper, splňující stejný práh OCR confidence.')
    show_diagnostics(manifest,selected,release_ok)
    query=st.text_input('Hledaný výraz',placeholder='např. amore, amor*, *mente, dol?r').strip()
    st.caption('Bez rozlišení velikosti písmen. * = libovolný počet znaků, ? = právě jeden znak. Hledá se celý výraz.')
    if not query:
        st.info('Zadejte hledaný výraz. Pokud není vybrána žádná opera, prohledává se celý korpus.')
        with st.expander('Inventář korpusu'):
            st.dataframe(pd.DataFrame({'Opera / verze':[opera_label(o) for o in operas]}),hide_index=True,use_container_width=True)
        return
    scope=selected or operas
    mask=search_mask(df,query,selected,min_conf)
    positions=np.flatnonzero(mask.to_numpy())
    freq=frequency_table(df,mask,scope)
    a,b=st.columns(2)
    a.metric('Výskyty',len(positions))
    b.metric('Opery s výskytem',f"{int(freq['Výskyty'].gt(0).sum())} / {len(freq)}")
    tab1,tab2,tab3,tab4=st.tabs(['Konkordance','Absolutní frekvence podle oper','Nalezené tvary','Porovnání profilů'])
    slug=profile_slug(profile)
    with tab1:
        if not len(positions):
            st.info('Nenalezen žádný výskyt. Zkuste wildcard nebo jiný tvar slova.')
        else:
            limit=st.selectbox('Výsledků na stránku',[50,100,250,500],index=1)
            pages=math.ceil(len(positions)/limit)
            key=hashlib.sha256(repr((query,selected,min_conf,limit,baseline_sha,manifest_sha,profile)).encode()).hexdigest()[:16]
            page=st.number_input('Stránka výsledků',min_value=1,max_value=pages,value=1,step=1,key='page_'+key)
            lo=(page-1)*limit
            res=concordance(df,positions[lo:lo+limit],trace=True)
            st.caption(f'Zobrazeno {lo+1}–{min(lo+limit,len(positions))} z {len(positions)} výskytů.')
            trace=st.checkbox('Zobrazit původní a aktivní ID záznamů',value=any(profile),key='trace_'+key)
            if not trace:
                res=res.drop(columns=['source_row','original_word_id','word_id','correction'])
            st.dataframe(res.rename(columns=LABELS),hide_index=True,use_container_width=True,
                         column_config={LABELS['left_context']:st.column_config.TextColumn(width='medium'),
                                        LABELS['match']:st.column_config.TextColumn(width='small'),
                                        LABELS['right_context']:st.column_config.TextColumn(width='medium')})
            export_key=(query,tuple(selected),min_conf,baseline_sha,manifest_sha,profile)
            if st.button('Připravit CSV všech konkordancí'):
                with st.spinner('Připravuji export…'):
                    st.session_state['export_data']=export_results(str(DATA),baseline_sha,profile,manifest_sha if any(profile) else '',query,tuple(selected),min_conf)
                    st.session_state['export_key']=export_key
            if st.session_state.get('export_key')==export_key:
                st.download_button('Stáhnout všechny konkordance (CSV)',st.session_state['export_data'],f'handel_konkordance_{slug}.csv','text/csv')
    with tab2:
        st.caption('Absolutní počty nalezených výrazů. Vybrané verze téže opery se sčítají; shodné pasáže nejsou deduplikovány.')
        st.bar_chart(freq.set_index('Opera')['Výskyty'])
        st.dataframe(freq,hide_index=True,use_container_width=True)
        st.download_button('Stáhnout frekvence (CSV)',marked_export(freq,profile,baseline_sha,manifest_sha),f'handel_frekvence_{slug}.csv','text/csv')
    with tab3:
        forms=df.loc[mask,'token'].value_counts().rename_axis('Tvar').reset_index(name='Výskyty')
        st.dataframe(forms,hide_index=True,use_container_width=True)
        st.download_button('Stáhnout nalezené tvary (CSV)',marked_export(forms,profile,baseline_sha,manifest_sha),f'handel_tvary_{slug}.csv','text/csv')
    with tab4:
        if not any(profile):
            st.info('Pro porovnání aktivujte alespoň jednu korekční vrstvu v levém panelu. Původní OCR je referenční profil.')
        else:
            with st.spinner('Porovnávám s původním OCR…'):
                original,_,_,_=load_corpus(str(DATA),baseline_sha,ORIGINAL,'')
                table,summary,omask,amask=compare_frequencies(original,df,query,selected,min_conf,scope)
            x,y,z=st.columns(3)
            x.metric('Původní OCR',summary['original'])
            y.metric('OCR + libreto',summary['active'],delta=summary['delta'],delta_color='off')
            z.metric('Relativní změna',fmt_num(summary['delta_pct'])+' %' if summary['delta_pct'] is not None else 'Nedefinována')
            den0=f'{summary["original_tokens"]:,}'.replace(',', ' ')
            den1=f'{summary["active_tokens"]:,}'.replace(',', ' ')
            st.caption('Na 10 000 kandidátů ve vybraných operách se stejným filtrem confidence: '
                       f'{fmt_num(summary["original_per_10000"])} → {fmt_num(summary["active_per_10000"])}. '
                       f'Jmenovatele: {den0} → {den1} tokenů.')
            st.bar_chart(table.set_index('Opera')[['OCR','OCR + libreto']])
            st.dataframe(table,hide_index=True,use_container_width=True)
            st.download_button('Stáhnout porovnání frekvencí (CSV)',comparison_export(table,profile,baseline_sha,manifest_sha),f'handel_porovnani_{slug}.csv','text/csv')
            st.subheader('Změny konkordančních kontextů')
            st.caption('Porovnávají se soubory všech nalezených výskytů v témže zdrojovém OCR záznamu, nikoli uměle spárované jednotlivé tokeny po změně segmentace. Údaj o pozici je součástí kontextu.')
            if st.checkbox('Vyhodnotit změny kontextů',value=False):
                try:
                    with st.spinner('Porovnávám kontexty…'):
                        delta=context_comparison(original,df,omask,amask)
                    if delta.empty:
                        st.info('V nalezených zdrojových záznamech nebyla zjištěna změna kontextu ani pozice.')
                    else:
                        st.metric('Zdrojové záznamy se změnou',len(delta))
                        ctxlabels={**LABELS,'hits_original':'Výskyty OCR','hits_active':'Výskyty po korekci',
                                   'contexts_original':'Původní kontexty','contexts_active':'Aktivní kontexty',
                                   'correction_active':'Zásah v aktivním záznamu'}
                        st.dataframe(delta.rename(columns=ctxlabels),hide_index=True,use_container_width=True)
                        st.download_button('Stáhnout změny kontextů (CSV)',comparison_export(delta.rename(columns=ctxlabels),profile,baseline_sha,manifest_sha),f'handel_kontexty_{slug}.csv','text/csv')
                except ValueError as e:
                    st.info(str(e))

if __name__=='__main__':
    main()
