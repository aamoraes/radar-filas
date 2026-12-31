"""Filas ao vivo do Radar: lê a ThemeParks.wiki (mesma fonte que o site usava no navegador)
e grava dados/agora.json, que o site lê em um arquivo público do GitHub.
Uso: python3 -I agora.py dados/agora.json"""
import json, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TPW = {6: '75ea578a-adc8-4116-a54d-dccb60765ef9', 5: '47f90d2c-e191-4239-a466-5892ef59a88b',
       7: '288747d1-8b4f-4a64-867e-ea7c9b27bad8', 8: '1c84a229-8862-4648-9c71-378ddd2c7693',
       65: 'eb3f4560-2383-4a36-9152-6b3e5ed6bc57', 64: '267615cc-8943-4c2a-ae2c-5da728ca591f',
       334: '12dbb85b-265f-44e6-bccf-f1faa17211fc'}
BASE = 'https://api.themeparks.wiki/v1/entity/'


def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'RadarOrlando/1.0'})
    return json.load(urllib.request.urlopen(r, timeout=30))


def hm(t):
    return t[11:16] if isinstance(t, str) else ''


def park(id_):
    lv = get(BASE + id_ + '/live')
    try:
        sc = get(BASE + id_ + '/schedule')
    except Exception:
        sc = {}
    hoje = datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d')  # dia de Orlando
    h = {'abre': '', 'fecha': '', 'early': '', 'evento': '', 'll': []}
    for x in sc.get('schedule', []):
        if x.get('date') != hoje:
            continue
        if x.get('type') == 'OPERATING':
            h['abre'] = hm(x.get('openingTime'))
            h['fecha'] = hm(x.get('closingTime'))
            h['ll'] = [{'nome': p.get('name', ''), 'preco': (p['price'].get('amount', 0)) / 100,
                        'disp': bool(p.get('available'))} for p in x.get('purchases', []) if p.get('price')]
        elif 'Early' in (x.get('description') or ''):
            h['early'] = hm(x.get('openingTime'))
        elif x.get('type') == 'TICKETED_EVENT':
            h['evento'] = (x.get('description') or 'Evento') + ' ' + hm(x.get('openingTime')) + '–' + hm(x.get('closingTime'))
    itens = []
    for x in lv.get('liveData', []):
        if x.get('entityType') != 'ATTRACTION':
            continue
        q = x.get('queue') or {}
        w = (q.get('STANDBY') or {}).get('waitTime')
        it = {'id': x.get('id'), 'nome': x.get('name'), 'area': '', 'aberto': x.get('status') == 'OPERATING',
              'min': w if isinstance(w, int) else 0, 'status': x.get('status') or ''}
        if q.get('SINGLE_RIDER') and q['SINGLE_RIDER'].get('waitTime') is not None:
            it['sr'] = q['SINGLE_RIDER']['waitTime']
        rt = q.get('RETURN_TIME') or q.get('PAID_RETURN_TIME')
        if rt and rt.get('state') == 'AVAILABLE' and rt.get('returnStart'):
            it['ll'] = hm(rt['returnStart'])
        if q.get('PAID_RETURN_TIME') and q['PAID_RETURN_TIME'].get('price'):
            it['ll_preco'] = q['PAID_RETURN_TIME']['price'].get('amount', 0) / 100
        itens.append(it)
    if not itens:
        return None
    return {'fonte': 'ThemeParks.wiki (ao vivo)', 'horario': h, 'itens': itens}


out = {'v': 1, 'atualizado': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'parques': {}}
for qt, id_ in TPW.items():
    try:
        d = park(id_)
    except Exception as e:
        print('falhou', qt, e, file=sys.stderr)
        continue
    if d:
        out['parques'][str(qt)] = d
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('parques:', len(out['parques']), '| itens:', sum(len(p['itens']) for p in out['parques'].values()))
