# uso: python3 -I nuitee_fotos.py hs.json pasta_hoteis  -> baixa as fotos que faltam e grava "foto" no json
import json,os,sys,urllib.request
j,pasta=sys.argv[1],sys.argv[2];os.makedirs(pasta,exist_ok=True);d=json.load(open(j));novas=[]
for h in d['hs']:
    u=h.pop('th','');fn=os.path.join(pasta,h['id']+'.jpg')
    if not os.path.exists(fn) and u.startswith('https://'):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'RadarOrlando/1.0'}),timeout=30).read()
            if b[:3]==b'\xff\xd8\xff' and len(b)<400000: open(fn,'wb').write(b);novas.append(fn)
        except Exception as e: print('falhou',h['id'],e)
    if os.path.exists(fn): h['foto']='hoteis/'+h['id']+'.jpg'
json.dump(d,open(j,'w'),ensure_ascii=False,separators=(',',':'))
print('novas',len(novas),'com foto',sum(1 for h in d['hs'] if h.get('foto')));open(j+'.novas','w').write('\n'.join(novas))
