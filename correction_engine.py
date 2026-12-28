"""Read-only CURDA OCR corpus profiles and comparisons.

The experimental layer is a view in memory. All source records/addresses remain
traceable. Correction CSVs are tied to the exact original CSV via SHA-256.
"""
from pathlib import Path
import hashlib, json, re, unicodedata
import numpy as np
import pandas as pd

TOKEN = re.compile(r"[^\W\d_]+(?:['’\-‐‑][^\W\d_]+)*", re.UNICODE)
WINDOW = 5
ORIGINAL = (False, False, False)  # segmentation, order, characters
COLS = ['opera','pdf_page','system','position','left_context','match','right_context']
TRACE = ['source_row','original_word_id','word_id','correction']
LABELS = {'opera':'Opera / verze','pdf_page':'Strana PDF','system':'Systém',
          'position':'Pozice','left_context':'5 slov nalevo','match':'Hledaný výraz',
          'right_context':'5 slov napravo','source_row':'Zdrojový řádek CSV',
          'original_word_id':'Původní word_id','word_id':'Aktivní word_id',
          'correction':'Zásah v záznamu','profile':'Profil','baseline_sha256':'SHA-256 původního CSV',
          'release_manifest_sha256':'SHA-256 korekčního manifestu'}
REQUIRED = {'opera','pdf_page','system','word_id','final_word','ocr_confidence'}

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def norm(s):
    return ''.join(c for c in unicodedata.normalize("NFKD",str(s).casefold()) if 'a'<=c<='z')

def opera_key(opera):
    m=re.match(r'HWV_(\d+)([a-z]*)_',opera)
    return (int(m[1]),m[2],opera) if m else (9999,'',opera)

def opera_label(opera):
    m=re.match(r'HWV_(\d+[a-z]*)_(.*)',opera)
    return f'{m[2].replace("_"," ")} (HWV {m[1]})' if m else opera

def opera_group(opera):
    m=re.match(r'HWV_(\d+)[a-z]*_(.*)',opera)
    return f'{m[2].replace("_"," ")} (HWV {m[1]})' if m else opera

def profile_slug(profile):
    parts=[key for key,active in zip(('segmentace','poradi','znaky'),profile) if active]
    return 'ocr-libretto-'+'-'.join(parts) if parts else 'ocr-original'

def profile_label(profile):
    parts=[key for key,active in zip(('segmentace','pořadí','znaky'),profile) if active]
    return 'OCR + libreto: '+', '.join(parts)+' (experimentální)' if parts else 'Původní OCR'

def check_release(path):
    """Check all declared table hashes and source hash, no data alteration."""
    path=Path(path); root=path.parent
    mpath=root/'corrections_manifest.json'
    m=json.loads(mpath.read_text(encoding='utf-8'))
    if sha(path)!=m['baseline_sha256']:raise ValueError('Nesouhlasí SHA-256 původního CSV; korekce nejsou použitelné pro tuto verzi.')
    if set(m['tables'])!={'lexikalni_navrhy.csv','poradi_navrhy.csv','prehled_oper.csv'}:raise ValueError('Neúplný korekční manifest.')
    for name,digest in m['tables'].items():
        if sha(root/name)!=digest:raise ValueError(f'Nesouhlasí SHA-256 korekčního souboru {name}.')
    return m,sha(mpath)

def read_raw(path):
    raw=pd.read_csv(path,keep_default_na=False)
    raw.columns=raw.columns.str.strip()
    missing=REQUIRED-set(raw.columns)
    if missing:raise ValueError('Chybějící sloupce: '+', '.join(sorted(missing)))
    for c in ['pdf_page','system','word_id']:
        raw[c]=pd.to_numeric(raw[c],errors='coerce').astype('Int64')
    raw['ocr_confidence']=pd.to_numeric(raw['ocr_confidence'],errors='coerce')
    raw['source_row']=np.arange(2,len(raw)+2,dtype=np.int64)
    raw['original_word_id']=raw['word_id'].copy()
    raw['correction']=''
    return raw

def as_int(v):
    if pd.isna(v) or str(v).strip().lower() in ('','nan','<na>'):return None
    f=float(v)
    if not f.is_integer():raise ValueError(f'Neceločíselná adresa: {v}')
    return int(f)

def enabled(s):
    return s.astype(str).str.strip().str.lower().eq('true')

def one_edit(a,b):
    if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))==1
    if abs(len(a)-len(b))!=1:return False
    longer,shorter=(a,b) if len(a)>len(b) else (b,a)
    i=0
    while i<len(shorter) and longer[i]==shorter[i]:i+=1
    return longer[i+1:]==shorter[i:]

def validate_address(row,opera,p,s,w):
    if row.opera!=opera or as_int(row.pdf_page)!=as_int(p) or as_int(row.system)!=as_int(s) or as_int(row.original_word_id)!=as_int(w):
        raise ValueError(f'Adresní nesoulad zdrojového řádku {row.source_row}.')

def apply_profile(raw,root,profile,manifest):
    """Apply selected proposals to a fresh copy. Do not write to filesystem."""
    sflag,oflag,cflag=map(bool,profile)
    res=raw.copy(deep=True)
    stats=dict(segmentation=0,character=0,order_proposals=0,order_changed_positions=0)
    if not any(profile):return res,stats
    root=Path(root)
    if len(res)!=manifest['baseline_rows']:raise ValueError('Nesouhlasí počet zdrojových záznamů.')
    l=pd.read_csv(root/'lexikalni_navrhy.csv',keep_default_na=False)
    o=pd.read_csv(root/'poradi_navrhy.csv',keep_default_na=False)
    l=l[enabled(l.enabled)];o=o[enabled(o.enabled)]
    seg=l[l.status.eq('segmentation_candidate')];char=l[l.status.eq('character_candidate')]
    if len(l)!=len(seg)+len(char) or l.source_row.duplicated().any():raise ValueError('Neznámé nebo duplicitní lexikální návrhy.')
    expected=manifest['layers']
    if (len(seg),len(char),len(o))!=(expected['segmentation'],expected['character'],expected['order_proposals']):raise ValueError('Počty aktivních návrhů nesouhlasí s manifestem.')
    if not l.review_status.isin(['unverified','previously_reviewed']).all() or not o.review_status.isin(['unverified','previously_reviewed']).all():raise ValueError('Neznámý stav návrhu.')
    def source(sr):
        idx=as_int(sr)-2
        if not 0<=idx<len(raw):raise ValueError('Neexistující zdrojový řádek.')
        row=raw.iloc[idx]
        if int(row.source_row)!=idx+2:raise ValueError('Nesoulad pořadí zdrojových záznamů.')
        return idx,row
    def mark(i,tag):
        prev=res.at[i,'correction'];res.at[i,'correction']=f'{prev}; {tag}' if prev else tag
    char_ids=set(char[char.review_status.eq('unverified')].source_row.astype(int))
    chosen=pd.concat([seg if sflag else seg.iloc[:0],char if cflag else char.iloc[:0]],ignore_index=True)
    for r in chosen.itertuples():
        i,row=source(r.source_row)
        validate_address(row,r.opera,r.pdf_page,r.system,r.word_id)
        if str(row.final_word)!=str(r.final_word) or not r.proposed_word or r.proposed_word==r.final_word:raise ValueError('Nesouhlasí původní znění návrhu.')
        x=TOKEN.findall(r.final_word);y=TOKEN.findall(r.proposed_word)
        if r.status=='segmentation_candidate':
            if (r.review_status=='unverified' and int(r.occurrences)!=1) or norm(r.final_word)!=norm(r.proposed_word) or len(x)==len(y):raise ValueError('Neplatný segmentační návrh.')
            tag='segmentace';stats['segmentation']+=1
        else:
            a=[norm(t) for t in x];b=[norm(t) for t in y]
            diff=[j for j,(u,v) in enumerate(zip(a,b)) if u!=v]
            if len(a)!=len(b) or len(diff)!=1 or not one_edit(a[diff[0]],b[diff[0]]) or not any(j!=diff[0] and len(u)>=4 and u==b[j] for j,u in enumerate(a)):raise ValueError('Neplatný znakový návrh.')
            tag='znaky';stats['character']+=1
        res.at[i,'final_word']=r.proposed_word
        mark(i,tag+(' (pilot)' if r.review_status=='previously_reviewed' else ''))
    if oflag:
        seen=set()
        for r in o.itertuples():
            old=list(map(int,str(r.old_ids).split(';'))); new=list(map(int,str(r.new_ids).split(';')))
            srows=list(map(int,str(r.source_rows_new).split(';')))
            if not (len(old)==len(new)==len(srows)==len(set(old)) and old==sorted(old) and sorted(new)==old and len(set(srows))==len(srows) and len(old)>=2):
                raise ValueError('Neplatná permutace word_id.')
            if seen.intersection(srows) or char_ids.intersection(srows):raise ValueError('Překrývající se pořadové či znakové návrhy.')
            if sum(u!=v for u,v in zip(old,new))!=int(r.changed_positions):raise ValueError('Nesouhlasí počet přesunů.')
            original_texts=[]
            for dest,oldid,sr in zip(old,new,srows):
                i,row=source(sr);validate_address(row,r.opera,r.pdf_page,r.system,oldid)
                original_texts.append(str(row.final_word))
                if dest!=oldid:
                    res.at[i,'word_id']=dest;mark(i,'pořadí'+(' (pilot)' if r.review_status=='previously_reviewed' else ''));stats['order_changed_positions']+=1
            if ' | '.join(original_texts)!=r.new_text or (r.review_status=='unverified' and norm(r.new_text)!=norm(r.reference)):raise ValueError('Nesouhlasí znění pořadového návrhu.')
            seen.update(srows);stats['order_proposals']+=1
        if stats['order_changed_positions']!=expected['order_changed_positions']:raise ValueError('Nesouhlasí součet přesunů.')
    return res,stats

def build_tokens(raw):
    """Original corpus tokenisation and system-bounded context, with traceability."""
    raw=raw.copy(deep=False)
    operas=sorted(raw.opera.unique(),key=opera_key)
    raw['_rank']=raw.opera.map({o:i for i,o in enumerate(operas)})
    raw=raw.sort_values(['_rank','pdf_page','system','word_id'],kind='stable').reset_index(drop=True)
    valid=raw.system.notna()&raw.pdf_page.notna()
    same=valid&valid.shift(fill_value=False)
    for c in ['opera','pdf_page','system']:
        same &= raw[c].eq(raw[c].shift()).fillna(False)
    raw['_group']=(~same).cumsum()
    raw['_tokens']=raw.final_word.astype(str).map(TOKEN.findall)
    keep=raw['_tokens'].str.len().gt(0)
    cols=['opera','pdf_page','system','word_id','original_word_id','source_row','correction','ocr_confidence','_group','_tokens']
    df=raw.loc[keep,cols].copy().explode('_tokens',ignore_index=True).rename(columns={'_tokens':'token'})
    df['_sub']=df.groupby('source_row',sort=False).cumcount()+1
    df['position']=(df.groupby('_group',sort=False).cumcount()+1).astype('Int64')
    df.loc[df.system.isna()|df.pdf_page.isna(),'position']=pd.NA
    groups=df['_group'].to_numpy()
    starts=np.flatnonzero(np.r_[True,groups[1:]!=groups[:-1]]) if len(groups) else np.array([],dtype=int)
    ends=np.r_[starts[1:],len(df)] if len(starts) else starts
    df['_start']=np.repeat(starts,ends-starts)
    df['_end']=np.repeat(ends,ends-starts)
    # Group ID not needed after boundaries are computed.
    return df.drop(columns=['_group']),operas,len(raw)

def eligible_mask(df,selected,min_conf):
    mask=pd.Series(True,index=df.index)
    if selected:mask &= df.opera.isin(selected)
    if min_conf>0:mask &= df.ocr_confidence.ge(min_conf)
    return mask

def search_mask(df,query,selected,min_conf):
    pattern=re.escape(query.strip().replace('’',"'")).replace(r'\*','.*').replace(r'\?','.')
    mask=df.token.str.replace('’',"'",regex=False).str.fullmatch(pattern,case=False,na=False)
    return mask&eligible_mask(df,selected,min_conf)

def concordance(df,positions,trace=True):
    positions=np.asarray(positions,dtype=int)
    result=df.iloc[positions][['opera','pdf_page','system','position','token']+TRACE].copy()
    words=df.token.to_numpy()
    starts=df['_start'].to_numpy()[positions];ends=df['_end'].to_numpy()[positions]
    result['left_context']=np.array([' '.join(words[max(s,p-WINDOW):p]) for p,s in zip(positions,starts)],dtype=object)
    result['right_context']=np.array([' '.join(words[p+1:min(e,p+WINDOW+1)]) for p,e in zip(positions,ends)],dtype=object)
    result=result.rename(columns={'token':'match'})
    result['opera']=result.opera.map(opera_label)
    return result[COLS+(TRACE if trace else [])].reset_index(drop=True)

def frequency_table(df,mask,operas):
    counts=df.loc[mask].groupby('opera').size().reindex(operas,fill_value=0)
    stats=pd.DataFrame({'opera':[opera_group(o) for o in operas],'hits':counts.to_numpy()})
    return stats.groupby('opera',sort=False,as_index=False).hits.sum().rename(columns={'opera':'Opera','hits':'Výskyty'})

def compare_frequencies(original,active,query,selected,min_conf,operas):
    b=search_mask(original,query,selected,min_conf);n=search_mask(active,query,selected,min_conf)
    bstats=frequency_table(original,b,operas).rename(columns={'Výskyty':'OCR'})
    nstats=frequency_table(active,n,operas).rename(columns={'Výskyty':'OCR + libreto'})
    t=bstats.merge(nstats,on='Opera',validate='one_to_one')
    t['Rozdíl']=t['OCR + libreto']-t['OCR']
    t['Změna (%)']=(100*t.Rozdíl/t.OCR.replace(0,np.nan)).round(2)
    bden=int(eligible_mask(original,selected,min_conf).sum());nden=int(eligible_mask(active,selected,min_conf).sum())
    base=int(b.sum());new=int(n.sum())
    summary=dict(original=base,active=new,delta=new-base,delta_pct=(100*(new-base)/base if base else None),
                 original_tokens=bden,active_tokens=nden,original_per_10000=10000*base/bden if bden else None,
                 active_per_10000=10000*new/nden if nden else None)
    return t,summary,b,n

def context_comparison(original,active,b,n,cap=25000):
    """Group all hits within each stable source OCR record; no one-to-one
    alignment of repeated hits assumed. Only differing records are returned."""
    if int(b.sum())+int(n.sum())>cap:raise ValueError(f'Příliš široký dotaz pro porovnání kontextů (limit {cap:,} výskytů v obou verzích dohromady).')
    def aggregate(df,mask):
        c=concordance(df,np.flatnonzero(mask.to_numpy()),trace=True)
        if c.empty:return pd.DataFrame(columns=['source_row','opera','pdf_page','system','original_word_id','word_id','hits','contexts','correction'])
        def ct(r):
            pos='?' if pd.isna(r.position) else str(r.position)
            return f'{pos}: {r.left_context} [ {r.match} ] {r.right_context}'.strip()
        c['context']=c.apply(ct,axis=1)
        return c.groupby('source_row',sort=False,as_index=False).agg(opera=('opera','first'),pdf_page=('pdf_page','first'),
            system=('system','first'),original_word_id=('original_word_id','first'),word_id=('word_id','first'),
            hits=('match','size'),contexts=('context',' | '.join),correction=('correction','first'))
    left=aggregate(original,b);right=aggregate(active,n)
    t=left.merge(right,on='source_row',how='outer',suffixes=('_original','_active'),validate='one_to_one')
    for col in ['hits_original','hits_active']:t[col]=pd.to_numeric(t[col],errors='coerce').fillna(0).astype(int)
    for col in ['contexts_original','contexts_active','correction_active']:t[col]=t[col].fillna('')
    t=t.loc[t.contexts_original.ne(t.contexts_active)|t.hits_original.ne(t.hits_active)].copy()
    t['opera']=t.opera_active.combine_first(t.opera_original)
    t['pdf_page']=t.pdf_page_active.combine_first(t.pdf_page_original)
    t['system']=t.system_active.combine_first(t.system_original)
    t['original_word_id']=t.original_word_id_active.combine_first(t.original_word_id_original)
    cols=['opera','pdf_page','system','source_row','original_word_id','hits_original','hits_active','contexts_original','contexts_active','correction_active']
    return t[cols].sort_values(['opera','pdf_page','system','source_row'],kind='stable').reset_index(drop=True)
