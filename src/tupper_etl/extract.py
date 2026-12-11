"""Extract: lee un PDF de Tupper Tips y devuelve una fila por clave de producto.

Usa la posición de cada palabra en la página (pdfplumber) para asociar
clave, nombre, capacidad/medidas y los precios "De:" (regular) y "A:" (oferta).
"""
import re
import pdfplumber

CODE_RE = re.compile(r'^(\d{1,2})?([A-Z]{1,3}-\d{1,5}[A-Z]{0,4}|[A-Z]{2,3}\d{3,5}[A-Z]{0,4})$')
SAP_RE = re.compile(r'^\d{7,8}$')
COLORS = set("""verde blanco rojo azul amarillo aqua rosa negro morado gris lila naranja coral menta turquesa beige café cafe
mostaza vino fucsia marino bugambilia transparente lavanda durazno arena oro plata""".split())
STOP = re.compile(r'^(Mide|Miden|Incluye|Cap\.|De:|DE:|A:|A SOLO|\$|Clave|Ver |Contiene|Medidas|C/U|\d+%)', re.I)

def segments(page):
    words = page.extract_words(keep_blank_chars=False, x_tolerance=1.5, y_tolerance=2)
    words.sort(key=lambda w:(round(w['top']), w['x0']))
    lines=[]
    for w in words:
        if lines and abs(lines[-1][-1]['top']-w['top'])<=2.5:
            lines[-1].append(w)
        else:
            lines.append([w])
    segs=[]
    for ln in lines:
        ln.sort(key=lambda w:w['x0'])
        cur=[ln[0]]
        for w in ln[1:]:
            if w['x0']-cur[-1]['x1']>12:
                segs.append(cur); cur=[w]
            else: cur.append(w)
        segs.append(cur)
    out=[]
    for s in segs:
        out.append({'x0':s[0]['x0'],'x1':s[-1]['x1'],'top':min(w['top'] for w in s),'words':s,
                    'text':' '.join(w['text'] for w in s)})
    return out, words

def num(tokens):
    # join tokens like '504.' '70' or '219.90' or '1,299.90'
    t=''.join(tokens).replace(',','')
    m=re.match(r'^(\d+\.?\d{0,2})',t)
    return float(m.group(1)) if m and m.group(1) not in ('',) else None

def price_labels(words):
    labs=[]
    for i,w in enumerate(words):
        t=w['text']
        kind=None
        if t in ('De:','DE:','De','DE') : kind='de'
        elif t in ('A:','SOLO:') : kind='a'
        if not kind: continue
        # number tokens: words to the right on same line within 110px
        cand=[x for x in words if abs(x['top']-w['top'])<=4 and 0<=x['x0']-w['x1']<=110 and re.match(r'^[\d.,]+$',x['text'])]
        cand.sort(key=lambda x:x['x0'])
        toks=[c['text'] for c in cand[:2]]
        if toks and toks[0].endswith('.') and len(toks)==1:
            # look for 2-digit cents nearby
            c2=[x for x in words if re.match(r'^\d{2}$',x['text']) and abs(x['top']-cand[0]['top'])<=14 and -5<=x['x0']-cand[0]['x0']<=90 and x is not cand[0]]
            if c2: toks.append(c2[0]['text'])
        if len(toks)==2 and not toks[0].endswith('.') and '.' in toks[0]: toks=toks[:1]
        v=num(toks) if toks else None
        if v is None:
            # number may be below (DE: on one line, value next line)
            c3=[x for x in words if re.match(r'^[\d.,]+$',x['text']) and 0<x['top']-w['top']<=16 and abs(x['x0']-w['x0'])<=60]
            if c3:
                c3.sort(key=lambda x:(x['top'],x['x0'])); v=num([c3[0]['text']])
        if v is not None and v>=10:
            labs.append({'kind':kind,'x':w['x0'],'top':w['top'],'val':v})
    return labs

def extract_catalog(path, catalog):
    """Devuelve una lista de dicts (una fila por clave encontrada)."""
    pdf=pdfplumber.open(path)
    rows=[]
    for pn,page in enumerate(pdf.pages,1):
        segs,words=segments(page)
        labs=price_labels(words)
        codes=[]
        for s in segs:
            ws=s['words']
            for i,w in enumerate(ws):
                t=w['text'].rstrip('·•').strip()
                m=CODE_RE.match(t)
                if not m: continue
                code=m.group(2)
                if re.match(r'^(TW|TT)\d',code): continue
                rest=[x['text'] for x in ws[i+1:]]
                sap=None; color=None
                r=[x for x in rest if x not in ('·','•')]
                if r and SAP_RE.match(r[0].strip('·')): sap=r[0]; r=r[1:]
                if r and not CODE_RE.match(r[0].rstrip('·•')): color=' '.join(r)
                codes.append({'code':code,'sap':sap,'x':w['x0'],'top':w['top'],'inline':color})
        codes.sort(key=lambda c:(c['top'],c['x']))
        W=page.width
        def colright(c):
            rs=[o['x'] for o in codes if o is not c and abs(o['top']-c['top'])<90 and o['x']>c['x']+25]
            rs+= [l['x'] for l in []]
            return (min(rs)-2) if rs else W
        def collines(c, y0, y1):
            cr=colright(c)
            ws=[w for w in words if c['x']-14<=w['x0'] and w['x1']<=cr+1 and y0<w['top']-c['top']<=y1]
            ws.sort(key=lambda w:(round(w['top']),w['x0']))
            lines=[]
            for w in ws:
                if lines and abs(lines[-1][-1]['top']-w['top'])<=2.5: lines[-1].append(w)
                else: lines.append([w])
            out=[]
            for ln in lines:
                ln.sort(key=lambda w:w['x0'])
                # keep only words contiguous from the left edge of the column
                keep=[ln[0]]
                for w in ln[1:]:
                    if w['x0']-keep[-1]['x1']>14: break
                    keep.append(w)
                if keep[0]['x0']>c['x']+14: continue
                out.append((keep[0]['top'],' '.join(w['text'] for w in keep)))
            return out
        def iscode(t):
            t=t.split()[0].rstrip('·•') if t.split() else ''
            return bool(CODE_RE.match(t))
        prev=None
        for c in codes:
            below=collines(c,3,110)
            name_lines=[]; color=c['inline']; med=[]; cap=[]; inc=[]; mode='name'
            if color and (CODE_RE.match(color.split()[0].rstrip('·•')) or re.match(r'^(A:|De:|\$|\d)',color)): color=None
            for top,t in below:
                if iscode(t): break
                if re.match(r'^(De:|DE:|A:|A SOLO|\$|\d+ ?%|MÁS DEL|C/U|Clave)',t,re.I): 
                    if re.match(r'^(De:|DE:|A:)',t,re.I): break
                    continue
                if re.match(r'^Mide',t,re.I): med.append(t); mode='med'; continue
                if re.match(r'^Cap\.',t,re.I) and mode!='inc': cap.append(t); mode='cap'; continue
                if re.match(r'^Incluye',t,re.I): inc.append(t); mode='inc'; continue
                if mode=='inc': inc.append(t); continue
                if mode=='med' and re.match(r'^aprox',t,re.I): med.append(t); continue
                if mode=='name' and len(name_lines)<3:
                    toks=t.split(); keep=[]
                    for i,tk in enumerate(toks):
                        if CODE_RE.match(tk.rstrip('\u00b7\u2022')): break
                        keep.append(tk)
                    cut=len(keep)<len(toks)
                    while keep and re.match(r'^\d{1,2}$',keep[-1]): keep.pop()
                    t=' '.join(keep)
                    if t and not re.match(r'^[\W\d]*$',t) and not t.lower().startswith('clave cat'): name_lines.append(t)
                    if cut: break
            name=' '.join(name_lines).strip()
            if color:
                color=re.sub(r'[\s\d.,$]+$','',color).strip() or None
            clave_above=[x for x in segs if 0<c['top']-x['top']<=14 and x['text'].lower().startswith('clave cat')]
            if clave_above:
                blk=[x for x in segs if 0<c['top']-x['top']<=140 and x['x1']>c['x']-40 and x['x0']<c['x']+110
                     and not re.match(r'^(A:|De:|\$|Cap\.|Clave|Incluye|MÁS|\d)',x['text'],re.I)]
                blk.sort(key=lambda x:x['top'])
                incl=[x['text'] for x in segs if 0<c['top']-x['top']<=140 and x['x1']>c['x']-40 and x['x0']<c['x']+110 and x['text'].startswith('Incluye')]
                if blk: name=blk[0]['text']
                if incl and not inc: inc=incl
            if not color and name and name.split()[0].lower() in COLORS and len(name.split())<=3:
                color=name; name=''
            if not name:
                # variant of previous code in the same column -> share its name
                if prev and abs(prev['x']-c['x'])<20 and 0<c['top']-prev['top']<60 and prev.get('name'):
                    name=prev['name']
                else:
                    above=collines(c,-45,-3)
                    above=[a for a in above if not iscode(a[1]) and not re.match(r'^(Cap\.|Mide|[\d ]+$|\d+ ?(ml|L|g)\b)',a[1],re.I)]
                    if above: name=above[-1][1]
            c['name']=name; prev=c
            def pick(kind):
                best=None
                cr=colright(c)
                for l in labs:
                    if l['kind']!=kind: continue
                    dy=l['top']-c['top']; dx=abs(l['x']-c['x'])
                    if l['x']>cr: dx+=150
                    score=dx*1.5 + (dy if dy>=0 else -dy*3)
                    if best is None or score<best[0]: best=(score,l)
                return best
            de=pick('de'); a=pick('a')
            def ok(b): return b is not None and b[0]<=250
            conf='alta' if (a and a[0]<=120) else ('media' if ok(a) else 'baja')
            if not ok(de): de=None
            if not ok(a): a=None
            if name and re.match(r'^[\W\d]*$',name): name=''
            rows.append({'confianza_precio':conf,'catalogo':catalog,'pagina':pn,'clave':c['code'],'codigo_sap':c['sap'],'nombre':name,'color':color,
              'medidas':' '.join(med),'capacidad':' '.join(cap),'incluye':' '.join(inc),
              'precio_regular':de[1]['val'] if de else None,'precio_oferta':a[1]['val'] if a else None,
              'score_de':round(de[0]) if de else None,'score_a':round(a[0]) if a else None})
    return rows
