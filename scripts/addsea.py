import json,shapely
from shapely.geometry import shape,box
import sys; sys.path.insert(0,'/home/user/scripts')
def enc(coords):
    o=[];px=py=0
    for x,y,*_ in coords:
        X=round(x*1e5);Y=round(y*1e5);o+=[X-px,Y-py];px,py=X,Y
    return o
def polys(g):
    if g.is_empty: return []
    if g.geom_type=='Polygon': return [g]
    if hasattr(g,'geoms'): return [p for x in g.geoms for p in polys(x)]
    return []
d=json.load(open('/home/user/geo/geo-maps-earth-seas-1m-0.6.0/package/map.geo.json'))
G=[shape(x) for x in (d.get('geometries') or [f['geometry'] for f in d['features']])]
for ci in range(10):
    f=f'/home/user/work/out/maps/map-{ci}.json';o=json.load(open(f))
    s,n,w,e=o['bb'];dx=(e-w)*.6;dy=(n-s)*.6;B=box(w-dx,s-dy,e+dx,n+dy);tol=(e-w)/2500
    out=[]
    for g in G:
        if not g.intersects(B): continue
        c=shapely.make_valid(shapely.clip_by_rect(g,*box(*B.buffer(dx*.1).bounds).bounds)).simplify(tol)
        for p in polys(shapely.clip_by_rect(c,*B.bounds)):
            if p.area>tol*tol*4: out.append([enc(p.exterior.coords)]+[enc(i.coords) for i in p.interiors])
    o['sea']=out;o.pop('land',None);json.dump(o,open(f,'w'),separators=(',',':'));print(ci,len(out))
