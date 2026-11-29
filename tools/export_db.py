import json,sqlite3,os
import xml.etree.ElementTree as ET
from xml.dom import minidom
def export(db,outdir,ver):
    os.makedirs(outdir,exist_ok=True)
    base=os.path.join(outdir,f'ThessTaste_db_v{ver}')
    json.dump(db,open(base+'.json','w'),ensure_ascii=False,indent=1)
    # SQLite
    if os.path.exists(base+'.db'): os.remove(base+'.db')
    c=sqlite3.connect(base+'.db')
    c.executescript('''
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE categories(id TEXT PRIMARY KEY,name TEXT NOT NULL,icon TEXT);
    CREATE TABLE shops(id TEXT PRIMARY KEY,name TEXT NOT NULL,category_id TEXT REFERENCES categories(id),
      region TEXT,area TEXT,address TEXT,city TEXT,phone TEXT,instagram TEXT,website TEXT,description TEXT,
      google_rating REAL,google_reviews INTEGER,google_category TEXT,lat REAL,lng REAL,maps_url TEXT,verified INTEGER,photo_url TEXT);
    CREATE TABLE shop_tags(shop_id TEXT REFERENCES shops(id),tag TEXT,PRIMARY KEY(shop_id,tag));
    CREATE TABLE shop_delivery(shop_id TEXT REFERENCES shops(id),service TEXT,PRIMARY KEY(shop_id,service));
    CREATE INDEX ix_shops_cat ON shops(category_id); CREATE INDEX ix_shops_region ON shops(region);
    CREATE VIEW v_shops AS SELECT s.*,c.name AS category_name,c.icon AS category_icon FROM shops s LEFT JOIN categories c ON c.id=s.category_id;
    ''')
    c.executemany('INSERT INTO meta VALUES(?,?)',[('version',db['version']),('updated',db['updated']),('app','ThessTaste'),('developer','Nikolaos K. Paridis (aka nikkpap)')])
    c.executemany('INSERT INTO categories VALUES(?,?,?)',[(x['id'],x['name'],x['icon']) for x in db['categories']])
    for s in db['shops']:
        gr=s.get('google_rating') or ''; rv=None; rr=None
        if gr:
            p=gr.split(' ')
            try: rr=float(p[0].replace(',','.'))
            except: pass
            if len(p)>1:
                try: rv=int(p[1].strip('()').replace('.',''))
                except: pass
        g=lambda k:(s.get(k) or None)
        c.execute('INSERT INTO shops VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(s['id'],s['name'],s['category'],g('region'),g('area'),g('address'),g('city'),
            g('phone'),g('instagram'),g('website'),g('description'),rr,rv,g('google_category'),s.get('lat'),s.get('lng'),g('maps_url'),int(bool(s.get('status',{}).get('verified'))),g('photo_url')))
        c.executemany('INSERT OR IGNORE INTO shop_tags VALUES(?,?)',[(s['id'],t) for t in s.get('tags',[])])
        c.executemany('INSERT OR IGNORE INTO shop_delivery VALUES(?,?)',[(s['id'],t) for t in s.get('delivery',[])])
    c.commit();c.close()
    # XML
    r=ET.Element('thesstaste',version=db['version'],updated=db['updated'])
    cs=ET.SubElement(r,'categories')
    for x in db['categories']: ET.SubElement(cs,'category',id=x['id'],icon=x['icon']).text=x['name']
    ss=ET.SubElement(r,'shops',count=str(len(db['shops'])))
    for s in db['shops']:
        e=ET.SubElement(ss,'shop',id=s['id'],category=s['category'],region=s.get('region',''))
        for k in ['name','address','area','city','phone','instagram','website','description','google_rating','google_category','lat','lng','maps_url','photo_url']:
            v=s.get(k)
            if v not in (None,''): ET.SubElement(e,k).text=str(v)
        if s.get('tags'):
            t=ET.SubElement(e,'tags')
            for x in s['tags']: ET.SubElement(t,'tag').text=x
        if s.get('delivery'):
            t=ET.SubElement(e,'delivery')
            for x in s['delivery']: ET.SubElement(t,'service').text=x
    open(base+'.xml','w').write(minidom.parseString(ET.tostring(r,encoding='unicode')).toprettyxml(indent='  '))
    return [base+x for x in ('.json','.db','.xml')]
