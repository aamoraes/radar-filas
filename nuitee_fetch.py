# uso: NUITEE_KEY=... python3 -I nuitee_fetch.py saida.json
import json,os,sys,urllib.request,datetime
K=os.environ['NUITEE_KEY'];B='https://api.liteapi.travel/v3.0'
hoje=datetime.date.today();ci=hoje+datetime.timedelta(days=60);co=ci+datetime.timedelta(days=7)
def post(p,b):
    r=urllib.request.Request(B+p,json.dumps(b).encode(),{'X-API-Key':K,'Content-Type':'application/json','accept':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=60))
out={}
for occ,lab in (([{'adults':2,'children':[10,7]}],'q4'),([{'adults':2}],'q2')):
    d=post('/hotels/rates',{'cityName':'Orlando','countryCode':'US','checkin':str(ci),'checkout':str(co),'currency':'BRL','guestNationality':'BR','occupancies':occ,'limit':80,'maxRatesPerHotel':1,'timeout':25})
    info={h['id']:h for h in d.get('hotels',[])}
    for h in d.get('data',[]):
        try:
            rt=h['roomTypes'][0];r=rt['rates'][0];tot=float(rt['offerRetailRate']['amount'])
        except Exception: continue
        i=info.get(h['hotelId'],{});o=out.setdefault(h['hotelId'],{'id':h['hotelId'],'nm':i.get('name',''),'est':i.get('stars'),'nota':i.get('rating'),'av':i.get('review_count'),'end':i.get('address',''),'th':i.get('thumbnail') or ''})
        o[lab]=round(tot/7,2);o[lab+'q']=(r.get('name') or '')[:60];o[lab+'r']=(r.get('cancellationPolicies') or {}).get('refundableTag')=='RFN'
VR=[220,250,213,229,201,230,207]
for cid in ('Orlando','Kissimmee','Davenport'):
    try: d=post('/hotels/rates',{'cityName':cid,'countryCode':'US','hotelTypeIds':VR,'checkin':str(ci),'checkout':str(co),'currency':'BRL','guestNationality':'BR','occupancies':[{'adults':4,'children':[10,7]}],'limit':50,'maxRatesPerHotel':1,'timeout':25})
    except Exception as e: print('casas',cid,e);continue
    info={h['id']:h for h in d.get('hotels',[])}
    for h in d.get('data',[]):
        try:
            rt=h['roomTypes'][0];r=rt['rates'][0];tot=float(rt['offerRetailRate']['amount'])
        except Exception: continue
        i=info.get(h['hotelId'],{});o=out.setdefault(h['hotelId'],{'id':h['hotelId'],'nm':i.get('name',''),'est':i.get('stars'),'nota':i.get('rating'),'av':i.get('review_count'),'end':i.get('address',''),'th':i.get('thumbnail') or ''})
        o['vr']=True;o['cid']=cid;o['q6']=round(tot/7,2);o['q6q']=(r.get('name') or '')[:60];o['q6r']=(r.get('cancellationPolicies') or {}).get('refundableTag')=='RFN'
res={'atualizado':str(hoje),'ref':[str(ci),str(co)],'sandbox':True,'fonte':'Nuitée (teste)','hs':sorted(out.values(),key=lambda x:x.get('q4') or x.get('q2') or x.get('q6') or 9e9)}
json.dump(res,open(sys.argv[1],'w'),ensure_ascii=False,separators=(',',':'))
print(len(res['hs']),'hotéis',res['ref'])
