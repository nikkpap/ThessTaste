#!/usr/bin/env python3
"""ThessTaste builder — Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
Reads database/ThessTaste_db_v*.json (latest) and produces:
  web/ThessTaste_v<APP>.html, web/index.html, android assets/index.html,
  database/ThessTaste_db_v<DB>.{json,db,xml}
Only the Python 3 standard library is needed."""
import json, os, glob, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from export_db import export
APP_VERSION = "1.0.6"

def latest_db():
    files = glob.glob(os.path.join(ROOT, 'database', 'ThessTaste_db_v*.json'))
    if not files: sys.exit('Δεν βρέθηκε database/ThessTaste_db_v*.json')
    key = lambda f: [int(x) for x in os.path.basename(f)[15:-5].split('.')]
    return max(files, key=key)

TAGTXT = {'burger':'burgers','pizza':'πίτσα','souvlaki':'σουβλάκια/γύρο','grill':'ψητά','chicken':'κοτόπουλο','sandwich':'σάντουιτς',
          'hot-dog':'hot dogs/λουκάνικα','pasta':'ζυμαρικά','sushi':'sushi','asian':'ασιατική κουζίνα','mexican':'μεξικάνικα',
          'seafood':'θαλασσινά','meze':'μεζέδες','bbq':'BBQ','brunch':'brunch','coffee':'καφέ','drinks':'ποτό/cocktails','crepes':'κρέπες',
          'ice-cream':'παγωτό','pastry':'γλυκά','pie':'πίτες/μπουγάτσα','italian':'ιταλική κουζίνα','greek':'ελληνική κουζίνα'}

def describe(s, cats):
    """Builds a short, original Greek description from the shop's data."""
    note = (s.get('note') or '').strip()
    kind = s.get('google_category') or cats.get(s['category'], '')
    where = s.get('area') or ''
    parts = []
    first = kind[:1].upper() + kind[1:] if kind else 'Μαγαζί'
    if where == 'Κέντρο': first += ' στο κέντρο της Θεσσαλονίκης'
    elif where and where not in ('-', 'Θεσσαλονίκη'): first += f' στην περιοχή {where}'
    elif s.get('region') == 'Θεσσαλονίκη': first += ' στη Θεσσαλονίκη'
    parts.append(first + '.')
    if note:
        import re as _re
        seen, frags = set(), []
        for f in _re.split(r'\s*[·,]\s*', note):
            k = f.strip().lower()
            if k and k not in seen:
                seen.add(k); frags.append(f.strip())
        note = ', '.join(frags)
        parts.append(note[:1].upper() + note[1:].rstrip('.') + '.')
    offer = [TAGTXT[t] for t in s.get('tags', []) if t in TAGTXT and TAGTXT[t].lower() not in note.lower()][:4]
    if offer: parts.append('Θα βρεις: ' + ', '.join(offer) + '.')
    extra = []
    if 'live-music' in s.get('tags', []): extra.append('ζωντανή μουσική')
    if 'view' in s.get('tags', []): extra.append('ωραία θέα')
    if 'cheap' in s.get('tags', []): extra.append('καλές τιμές')
    if s.get('delivery'): extra.append('delivery (' + ', '.join(s['delivery']) + ')')
    if extra: parts.append('Ξεχωρίζει για ' + ', '.join(extra) + '.')
    gr = s.get('google_rating')
    if gr:
        p = gr.split(' ')
        parts.append(f'Βαθμολογία Google ★ {p[0]}' + (f' από {p[1].strip("()")} κριτικές.' if len(p) > 1 else '.'))
    return ' '.join(parts)

def main():
    src = latest_db()
    db = json.load(open(src, encoding='utf-8'))
    cats = {c['id']: c['name'] for c in db['categories']}
    keep = ['id','name','category','address','area','phone','instagram','delivery','tags','region','maps_url',
            'description','website','google_rating','google_category','lat','lng','media','photo_url']
    RULES = [  # (tag, keywords in google_category / description / name)
        ('burger', ['χάμπουργκερ','burger','smash']), ('pizza', ['πιτσαρ','pizza','πίτσα']),
        ('souvlaki', ['σουβλ','γύρο','γυράδ','πιτόγυρ']), ('grill', ['ψητοπωλ','ψησταρ','σχάρα','μπριζολ','κεμπαπ','steak']),
        ('chicken', ['κοτόπουλ','chicken']), ('sandwich', ['σαντουιτ','σάντουιτ','sandwich']), ('hot-dog', ['λουκάνικ','hot dog']),
        ('pasta', ['ζυμαρικ','pasta','μακαρον','noodles']), ('sushi', ['σούσι','sushi']), ('asian', ['asian','ιαπων','bao','ατμό']),
        ('mexican', ['μεξικ','burrito','taco']), ('seafood', ['θαλασσιν','ψαρ','γαρίδ','ιχθυ']), ('meze', ['μεζε','τσιπουρ','ρακή','καφενε']),
        ('brunch', ['brunch','pancake','ολοήμερο','πρωινό']), ('coffee', ['καφετέρ','καφέ','coffee','cafe']),
        ('drinks', ['μπαρ','bar','κοκτέιλ','cocktail','παμπ','pub','κλαμπ','club']), ('crepes', ['κρέπ','κρεπερ']),
        ('ice-cream', ['παγωτ']), ('pastry', ['ζαχαροπλαστ','πατισερ','γλυκ','cookie','σουφλ','croffle','μπισκότ']),
        ('pie', ['πίτα','πίτες','μπουγάτσ','τυρόπιτ','αρτοποι','croissant']), ('italian', ['ιταλικ']),
        ('greek', ['ελληνικό εστιατ','παραδοσιακ','χωριάτικ']), ('cheap', ['οικονομικ','από 3','καλές τιμές','€/άτομο']),
        ('view', ['θέα','ταράτσα','rooftop','θάλασσα','παραλία']), ('live-music', ['ζωντανή μουσική','μπουζούκια','μουσικό','live'])]
    PH = {}  # cover photos from each shop's own official website (tools/photos.tsv: id<TAB>url)
    pf = os.path.join(ROOT, 'tools', 'photos.tsv')
    if os.path.exists(pf):
        for ln in open(pf, encoding='utf-8'):
            if '\t' in ln: k, u = ln.rstrip('\n').split('\t', 1); PH[k] = u.strip()
    FX = {}  # manual corrections found on the web (tools/fixes.json: id -> fields)
    ff = os.path.join(ROOT, 'tools', 'fixes.json')
    if os.path.exists(ff): FX = json.load(open(ff, encoding='utf-8'))
    for s in db['shops']:
        s.update(FX.get(s['id'], {}))
        if PH.get(s['id']): s['photo_url'] = PH[s['id']]
        txt = ' '.join([s.get('google_category',''), s.get('description',''), s['name']]).lower()
        tags = set(s.get('tags', []))
        for t, kws in RULES:
            if any(k in txt for k in kws): tags.add(t)
        s['tags'] = sorted(tags)
        if 'note' not in s: s['note'] = s.get('description', '')
        s['description'] = describe(s, cats)
    seed = {"version": db['version'], "updated": db['updated'], "categories": db['categories'],
            "shops": [{k: s[k] for k in keep if s.get(k) not in (None, '', [])} for s in db['shops']]}
    tpl = open(os.path.join(ROOT, 'tools', 'app_template.html'), encoding='utf-8').read()
    html = tpl.replace('/*__SEED__*/null', json.dumps(seed, ensure_ascii=False, separators=(',', ':'))).replace('__VERSION__', APP_VERSION)
    os.makedirs(os.path.join(ROOT, 'web'), exist_ok=True)
    for old in glob.glob(os.path.join(ROOT, 'web', 'ThessTaste_v*.html')): os.remove(old)
    out = os.path.join(ROOT, 'web', f'ThessTaste_v{APP_VERSION}.html')
    open(out, 'w', encoding='utf-8').write(html)
    shutil.copy(out, os.path.join(ROOT, 'web', 'index.html'))
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)          # GitHub Pages (main /docs)
    shutil.copy(out, os.path.join(ROOT, 'docs', 'index.html'))
    open(os.path.join(ROOT, 'docs', '.nojekyll'), 'w').close()
    assets = os.path.join(ROOT, 'android', 'app', 'src', 'main', 'assets')
    os.makedirs(assets, exist_ok=True)
    shutil.copy(out, os.path.join(assets, 'index.html'))
    files = export(db, os.path.join(ROOT, 'database'), db['version'])
    print('✔', os.path.relpath(out, ROOT), f'({len(html)//1024} KB)')
    for f in files: print('✔', os.path.relpath(f, ROOT))

if __name__ == '__main__':
    main()
