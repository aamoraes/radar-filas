"""Confere os links do site do Radar e as ofertas vencidas.
Uso: python3 -I links.py site/dados.json relatorios/links.json"""
import json, sys, datetime, urllib.request, urllib.error, concurrent.futures as cf

d = json.load(open(sys.argv[1]))
hoje = datetime.date.today().isoformat()
itens = []
for sec in ('ofertas', 'lojas', 'cashback', 'precos', 'furafila', 'alertas'):
    for x in d.get(sec, []) or []:
        u = x.get('link') or ''
        if u.startswith('http'):
            itens.append({'onde': sec, 'nome': x.get('loja') or x.get('produto') or x.get('titulo') or x.get('id') or '', 'link': u})
vist = {}
for i in itens:
    vist.setdefault(i['link'], []).append(i)

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'


def testa(u):
    for metodo in ('HEAD', 'GET'):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, method=metodo, headers={'User-Agent': UA, 'Accept-Language': 'pt-BR,pt;q=0.9'}), timeout=25)
            return r.status
        except urllib.error.HTTPError as e:
            if metodo == 'HEAD' and e.code in (403, 405, 400, 429, 501):
                continue
            return e.code
        except Exception as e:
            if metodo == 'HEAD':
                continue
            return 'erro: ' + type(e).__name__
    return 'erro'


res = {}
with cf.ThreadPoolExecutor(8) as ex:
    for u, s in zip(vist, ex.map(testa, list(vist))):
        res[u] = s
# 403 e 429 costumam ser bloqueio de robô, não link quebrado: vão para "conferir"
quebrados, conferir = [], []
for u, s in res.items():
    for i in vist[u]:
        o = dict(i, status=s)
        if isinstance(s, int) and s in (404, 410):
            quebrados.append(o)
        elif not (isinstance(s, int) and s < 400):
            conferir.append(o)
vencidas = [{'id': x.get('id'), 'loja': x.get('loja'), 'validade': x.get('validade')} for x in d.get('ofertas', []) or []
            if x.get('validade') and x['validade'] < hoje and not str(x.get('status', '')).startswith('Encerrado')]
out = {'quando': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'dados_de': d.get('atualizado'), 'links': len(vist),
       'quebrados': quebrados, 'conferir': conferir, 'ofertas_vencidas': vencidas}
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
print('links', len(vist), '| quebrados', len(quebrados), '| conferir', len(conferir), '| vencidas', len(vencidas))
