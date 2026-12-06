import json,sys,os,unicodedata
from shapely.geometry import shape,Polygon,LineString,box,MultiPolygon
from shapely.ops import linemerge,polygonize,unary_union
SRC=sys.argv[1]; OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
meta=json.load(open('/home/user/work/out/listings.json'))['meta']
SL={'Bangkok':'bangkok','Cape Town':'cape-town','Hong Kong':'hong-kong','Istanbul':'istanbul','Mexico City':'mexico-city','New York':'new-york','Paris':'paris','Rio de Janeiro':'rio-de-janeiro','Rome':'rome','Sydney':'sydney'}
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',str(s)) if not unicodedata.combining(c)).lower().replace('-',' ').replace("'",'').strip()
def enc(coords):
    o=[];px=py=0
    for x,y,*_ in coords:
        X=round(x*1e5);Y=round(y*1e5);o+= [X-px,Y-py];px,py=X,Y
    return o
def polys(g):
    if g.is_empty: return []
    if g.geom_type=='Polygon': return [g]
    if hasattr(g,'geoms'): return [p for x in g.geoms for p in polys(x)]
    return []
def lines(g):
    if g.is_empty: return []
    if g.geom_type=='LineString': return [g]
    if hasattr(g,'geoms'): return [p for x in g.geoms for p in lines(x)]
    return []
def pring(p): return [enc(p.exterior.coords)]+[enc(i.coords) for i in p.interiors]
land_src=json.load(open('/home/user/geo/geo-maps-earth-lands-1m-0.6.0/package/map.geo.json'))
land_src=[shape(g) for g in (land_src.get('geometries') or [f['geometry'] for f in land_src['features']])]
riv_src=json.load(open('/home/user/geo/geo-maps-earth-rivers-10m-0.6.0/package/map.geo.json'))
riv_src=[shape(g) for g in (riv_src.get('geometries') or [f['geometry'] for f in riv_src['features']])]
report={}
for ci,city in enumerate(meta['cities']):
    s,n,w,e=meta['bbox'][str(ci)]; dy=(n-s)*.06; dx=(e-w)*.06; B=box(w-dx,s-dy,e+dx,n+dy); tol=(e-w)/2500
    o={'bb':[s-dy,n+dy,w-dx,e+dx],'land':[],'water':[],'river':[],'park':[],'road':[],'nb':[]}
    import shapely
    lp=[p for g in land_src if g.intersects(B) for p in polys(shapely.clip_by_rect(shapely.make_valid(shapely.clip_by_rect(g,*B.buffer((B.bounds[2]-B.bounds[0])*.05).bounds)).simplify(tol),*B.bounds))]
    o['land']=[pring(p) for p in lp if p.area>tol*tol*4]
    osmf=f'{SRC}/osm-{SL[city]}.json'
    if os.path.exists(osmf):
        els=json.load(open(osmf)).get('elements',[])
        cls={'motorway':0,'trunk':0,'primary':1,'secondary':2,'tertiary':3}
        wl=[];pk=[];rl=[]
        for el in els:
            t=el.get('tags',{})
            if el['type']=='way' and 'geometry' in el:
                pts=[(g['lon'],g['lat']) for g in el['geometry'] if g]
                if len(pts)<2: continue
                if 'highway' in t:
                    ls=LineString(pts).simplify(tol/2)
                    o['road'].append([cls.get(t['highway'],3)]+enc(ls.coords))
                elif t.get('waterway') in ('river','canal'): rl.append(LineString(pts))
                elif t.get('natural')=='coastline': pass
                else:
                    if len(pts)>=4 and pts[0]==pts[-1]:
                        p=Polygon(pts)
                        if not p.is_valid: p=p.buffer(0)
                        (pk if (t.get('leisure')=='park' or t.get('landuse')=='forest') else wl).append(p)
            elif el['type']=='relation':
                segs=[LineString([(g['lon'],g['lat']) for g in m['geometry'] if g]) for m in el.get('members',[]) if m.get('role')=='outer' and m.get('geometry') and len(m['geometry'])>1]
                if segs:
                    for p in polygonize(linemerge(segs)): wl.append(p)
        def keep(ps,minA):
            out=[]
            for p in ps:
                for q in polys(shapely.clip_by_rect(p.simplify(tol),*B.bounds)):
                    if q.area>=minA: out.append(pring(q))
            return out
        o['water']=keep(wl,tol*tol*30); o['park']=keep(pk,tol*tol*60)
        for l in rl:
            for q in lines(l.intersection(B)): o['river'].append(enc(q.simplify(tol).coords))
    else:
        for g in riv_src:
            for q in polys(shapely.clip_by_rect(g,*B.bounds)):
                q=q.simplify(tol/3)
                pass
    nbf=f'{SRC}/nb-{SL[city]}.geojson'; matched=0
    if os.path.exists(nbf):
        names={norm(nm):k for k,(c,nm) in enumerate(meta['nbs']) if c==ci}
        for f in json.load(open(nbf))['features']:
            nm=f['properties'].get('neighbourhood') or f['properties'].get('name')
            k=names.get(norm(nm))
            if k is None: continue
            matched+=1
            g=shape(f['geometry']).simplify(tol)
            o['nb'].append([k,[pring(p) for p in polys(g)]])
    json.dump(o,open(f'{OUT}/map-{ci}.json','w'),separators=(',',':'))
    report[city]=dict(land=len(o['land']),water=len(o['water']),park=len(o['park']),road=len(o['road']),river=len(o['river']),nb=f"{matched}/{sum(1 for c,_ in meta['nbs'] if c==ci)}",kb=os.path.getsize(f'{OUT}/map-{ci}.json')//1024)
for k,v in report.items(): print(k,v)
