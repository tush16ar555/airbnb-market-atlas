import pandas as pd, numpy as np, json, re, sys
OUT='/home/user/work/out/'
A='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
def pack(arr,w):
    arr=np.clip(np.asarray(arr,dtype=np.int64),0,64**w-1)
    cols=[]
    for k in range(w-1,-1,-1):
        cols.append(np.array(list(A))[(arr//(64**k))%64])
    return ''.join(np.char.add.reduce(cols) if False else [''.join(t) for t in zip(*cols)])
def fix(s):
    if not isinstance(s,str): return ''
    try: return s.encode('latin-1').decode('utf-8')
    except Exception: return s
df=pd.read_csv('/mnt/project-files/Listings.csv',encoding='latin-1',low_memory=False)
for c in ['name','neighbourhood','host_location']: df[c]=df[c].map(fix)
FX={'Paris':('EUR',1.21),'Rome':('EUR',1.21),'New York':('USD',1.0),'Sydney':('AUD',0.77),'Rio de Janeiro':('BRL',0.185),
'Istanbul':('TRY',0.14),'Mexico City':('MXN',0.049),'Bangkok':('THB',0.033),'Cape Town':('ZAR',0.067),'Hong Kong':('HKD',0.129)}
cities=sorted(df.city.unique()); cidx={c:i for i,c in enumerate(cities)}
df['ci']=df.city.map(cidx)
nbs=df.groupby(['city','neighbourhood']).size().reset_index()[['city','neighbourhood']]
nbs['i']=range(len(nbs)); nbkey={(r.city,r.neighbourhood):r.i for r in nbs.itertuples()}
df['nb']=[nbkey[(c,n)] for c,n in zip(df.city,df.neighbourhood)]
rooms=['Entire place','Private room','Hotel room','Shared room']; df['rm']=df.room_type.map({r:i for i,r in enumerate(rooms)})
def pg(p):
    p=re.sub(r'^(Entire |Private room in |Shared room in |Room in |Shared room in )','',p).strip()
    p=p[0].upper()+p[1:] if p else 'Other'
    return p
df['pg']=df.property_type.map(pg)
top=df.pg.value_counts(); keep=list(top.index[:22]); df.loc[~df.pg.isin(keep),'pg']='Other'
props=sorted(df.pg.unique(),key=lambda x:(x=='Other',-top.get(x,0))); df['pi']=df.pg.map({p:i for i,p in enumerate(props)})
df['usd']=(df.price*df.city.map(lambda c:FX[c][1])).round().astype(int)
# outlier flag: price > Q3+3IQR or < Q1-... within city x room, also price==0
g=df.groupby(['city','room_type']).usd
q1=g.transform(lambda s:s.quantile(.25)); q3=g.transform(lambda s:s.quantile(.75))
df['out']=((df.usd>q3+3*(q3-q1))|(df.usd<=0)).astype(int)
yn=lambda c:(df[c]=='t').astype(int)
df['flags']=yn('host_is_superhost')+2*yn('instant_bookable')+4*yn('host_identity_verified')+8*yn('host_has_profile_pic')+16*df.out
hosts={h:i for i,h in enumerate(df.host_id.unique())}; df['hi']=df.host_id.map(hosts)
def mi(s):  # months since 2008-01, +1, 0=NA
    d=pd.to_datetime(s,errors='coerce'); v=(d.dt.year-2008)*12+d.dt.month; return v.fillna(0).astype(int)
df['hs']=mi(df.host_since)
rt=['within an hour','within a few hours','within a day','a few days or more']; df['rt']=df.host_response_time.map({r:i+1 for i,r in enumerate(rt)}).fillna(0).astype(int)
na1=lambda c,m=1:(df[c]*m).round().fillna(-1).astype(int)+1
AM=['Wifi','Kitchen','Air conditioning','Heating','Washer','Dryer','TV','Dedicated workspace','Elevator','Free parking on premises','Pool','Gym','Dishwasher','Patio or balcony','Private entrance','Breakfast','Hot tub','Self check-in','Coffee maker','Long term stays allowed','Host greets you','Garden or backyard','Pets allowed','Smoke alarm']
am=[json.loads(a) for a in df.amenities]
df['amc']=[len(a) for a in am]
df['amm']=[sum(1<<i for i,x in enumerate(AM) if x in set(a)) for a in am]
bb=df.groupby('ci')[['latitude','longitude']].agg(['min','max'])
lat0=df.ci.map(bb[('latitude','min')]); lat1=df.ci.map(bb[('latitude','max')]); lon0=df.ci.map(bb[('longitude','min')]); lon1=df.ci.map(bb[('longitude','max')])
df['la']=((df.latitude-lat0)/(lat1-lat0)*4095).round().astype(int); df['lo']=((df.longitude-lon0)/(lon1-lon0)*4095).round().astype(int)
# reviews
r=pd.read_csv('/mnt/project-files/Reviews.csv',usecols=['listing_id','date'],parse_dates=['date'])
r['y']=r.date.dt.year.clip(2014,2021); r['m']=(r.date.dt.year-2008)*12+r.date.dt.month
yc=r.groupby(['listing_id','y']).size().unstack(fill_value=0)
YEARS=list(range(2014,2022))
yc=yc.reindex(columns=YEARS,fill_value=0)
fl=r.groupby('listing_id').m.agg(['min','max'])
df=df.join(yc,on='listing_id').join(fl,on='listing_id')
for y in YEARS: df[y]=df[y].fillna(0).astype(int)
df['fr']=df['min'].fillna(0).astype(int); df['lr']=df['max'].fillna(0).astype(int)
print('reviews matched', df[YEARS].sum().sum(), 'of', len(r))
# monthly cube city x room x month
lm=df.set_index('listing_id')[['ci','rm']]
rr=r.join(lm,on='listing_id',how='inner')
cube=rr.groupby(['ci','rm','m']).size().reset_index(name='n')
cols={'ci':(df.ci,1),'nb':(df.nb,2),'rm':(df.rm,1),'pi':(df.pi,1),'usd':(df.usd,3),'acc':(df.accommodates,1),'bd':(na1('bedrooms'),1),
'rat':(na1('review_scores_rating'),2),'sAcc':(na1('review_scores_accuracy'),1),'sCln':(na1('review_scores_cleanliness'),1),'sChk':(na1('review_scores_checkin'),1),
'sCom':(na1('review_scores_communication'),1),'sLoc':(na1('review_scores_location'),1),'sVal':(na1('review_scores_value'),1),
'fl':(df['flags'],1),'hi':(df.hi,3),'hs':(df.hs,2),'rt':(df.rt,1),'rr':(na1('host_response_rate',100),2),'ar':(na1('host_acceptance_rate',100),2),
'hl':(df.host_total_listings_count.fillna(0).astype(int),2),'la':(df.la,2),'lo':(df.lo,2),'mn':(df.minimum_nights,2),'amc':(df.amc,1),'amm':(df.amm,4),
'fr':(df.fr,2),'lr':(df.lr,2)}
for y in YEARS: cols['y%d'%y]=(df[y],2)
data={'n':len(df),'w':{k:w for k,(s,w) in cols.items()},'c':{k:pack(s.values,w) for k,(s,w) in cols.items()}}
meta={'cities':cities,'fx':{c:FX[c] for c in cities},'rooms':rooms,'props':props,'amen':AM,'rt':rt,'years':YEARS,
'nbs':[[int(cidx[r.city]),r.neighbourhood] for r in nbs.itertuples()],
'bbox':{int(i):[float(bb.loc[i,('latitude','min')]),float(bb.loc[i,('latitude','max')]),float(bb.loc[i,('longitude','min')]),float(bb.loc[i,('longitude','max')])] for i in bb.index},
'cube':cube.values.tolist(),'reviewsTotal':int(len(r)),'reviewRange':[str(r.date.min().date()),str(r.date.max().date())]}
data['meta']=meta
json.dump(data,open(OUT+'listings.json','w'),separators=(',',':'))
names={'id':df.listing_id.tolist(),'name':[n[:60] for n in df.name.fillna('')],'host':[int(h) for h in df.host_id.unique()]}
json.dump(names,open(OUT+'names.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(props),props); print(df[['usd','out']].describe())
