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
APP_VERSION = "1.0.1"

def latest_db():
    files = glob.glob(os.path.join(ROOT, 'database', 'ThessTaste_db_v*.json'))
    if not files: sys.exit('Δεν βρέθηκε database/ThessTaste_db_v*.json')
    key = lambda f: [int(x) for x in os.path.basename(f)[15:-5].split('.')]
    return max(files, key=key)

def main():
    src = latest_db()
    db = json.load(open(src, encoding='utf-8'))
    keep = ['id','name','category','address','area','phone','instagram','delivery','tags','region','maps_url',
            'description','website','google_rating','google_category','lat','lng']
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
    for s in db['shops']:
        txt = ' '.join([s.get('google_category',''), s.get('description',''), s['name']]).lower()
        tags = set(s.get('tags', []))
        for t, kws in RULES:
            if any(k in txt for k in kws): tags.add(t)
        s['tags'] = sorted(tags)
    seed = {"version": db['version'], "updated": db['updated'], "categories": db['categories'],
            "shops": [{k: s[k] for k in keep if s.get(k) not in (None, '', [])} for s in db['shops']]}
    tpl = open(os.path.join(ROOT, 'tools', 'app_template.html'), encoding='utf-8').read()
    html = tpl.replace('/*__SEED__*/null', json.dumps(seed, ensure_ascii=False, separators=(',', ':'))).replace('__VERSION__', APP_VERSION)
    os.makedirs(os.path.join(ROOT, 'web'), exist_ok=True)
    for old in glob.glob(os.path.join(ROOT, 'web', 'ThessTaste_v*.html')): os.remove(old)
    out = os.path.join(ROOT, 'web', f'ThessTaste_v{APP_VERSION}.html')
    open(out, 'w', encoding='utf-8').write(html)
    shutil.copy(out, os.path.join(ROOT, 'web', 'index.html'))
    assets = os.path.join(ROOT, 'android', 'app', 'src', 'main', 'assets')
    os.makedirs(assets, exist_ok=True)
    shutil.copy(out, os.path.join(assets, 'index.html'))
    files = export(db, os.path.join(ROOT, 'database'), db['version'])
    print('✔', os.path.relpath(out, ROOT), f'({len(html)//1024} KB)')
    for f in files: print('✔', os.path.relpath(f, ROOT))

if __name__ == '__main__':
    main()
