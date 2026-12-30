# uso: NUITEE_KEY=... python3 -I nuitee_disp.py pedidos.json saida_dir
# pedidos.json: lista de {"id","de","ate","occ":[{"adults":n,"children":[idades]}]}
import json,os,sys,urllib.request,datetime
K=os.environ['NUITEE_KEY'];B='https://api.liteapi.travel/v3.0'
def post(p,b):
    r=urllib.request.Request(B+p,json.dumps(b).encode(),{'X-API-Key':K,'Content-Type':'application/json','accept':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=90))
def linha(h):
    tot=0;rb=True;fee=0
    for rt in h.get('roomTypes',[])[:1]:
        tot=float(rt['offerRetailRate']['amount'])
        for r in rt.get('rates',[]):
            rb=rb and (r.get('cancellationPolicies') or {}).get('refundableTag')=='RFN'
            for t in (r.get('retailRate') or {}).get('taxesAndFees') or []:
                if not t.get('included'):fee+=float(t.get('amount') or 0)
    return [round(tot,2),rb,round(fee,2)] if tot>0 else None
P=json.load(open(sys.argv[1]));os.makedirs(sys.argv[2],exist_ok=True);hoje=datetime.date.today().isoformat();vistos=set()
for q in P:
    i=str(q.get('id',''))
    if not i.startswith('disp_') or i in vistos or str(q.get('de',''))<=hoje:continue
    vistos.add(i);occ=q['occ'];out={}
    try:
        d=post('/hotels/rates',{'cityName':'Orlando','countryCode':'US','checkin':q['de'],'checkout':q['ate'],'currency':'BRL','guestNationality':'BR','occupancies':occ,'limit':200,'maxRatesPerHotel':1,'timeout':30})
        for h in d.get('data',[]):
            l=linha(h)
            if l:out[h['hotelId']]=l
        pes=sum(o['adults']+len(o.get('children',[])) for o in occ);ad=sum(o['adults'] for o in occ);ch=[c for o in occ for c in o.get('children',[])]
        for cid in ('Orlando','Kissimmee','Davenport'):
            try:
                d=post('/hotels/rates',{'cityName':cid,'countryCode':'US','hotelTypeIds':[220,250,213,229,201,230,207],'checkin':q['de'],'checkout':q['ate'],'currency':'BRL','guestNationality':'BR','occupancies':[{'adults':ad,'children':ch}],'limit':60,'maxRatesPerHotel':1,'timeout':30})
                for h in d.get('data',[]):
                    l=linha(h)
                    if l:out[h['hotelId']]=l
            except Exception as e:print('casas',cid,e)
    except Exception as e:
        print('falhou',i,e);continue
    doc={'quando':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'de':q['de'],'ate':q['ate'],'n':len(out),'h':out}
    json.dump(doc,open(os.path.join(sys.argv[2],i+'.json'),'w'),separators=(',',':'))
    print(i,len(out),'hotéis')
