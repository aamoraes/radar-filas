"""Filas de agora no formato do banco dos sites: um arquivo pNN.json por parque.
Uso: python3 -I banco.py PASTA"""
import json, os, re, sys, unicodedata, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

P = {6: '75ea578a-adc8-4116-a54d-dccb60765ef9', 5: '47f90d2c-e191-4239-a466-5892ef59a88b', 7: '288747d1-8b4f-4a64-867e-ea7c9b27bad8',
     8: '1c84a229-8862-4648-9c71-378ddd2c7693', 65: 'eb3f4560-2383-4a36-9152-6b3e5ed6bc57', 64: '267615cc-8943-4c2a-ae2c-5da728ca591f',
     334: '12dbb85b-265f-44e6-bccf-f1faa17211fc', 67: 'fe78a026-b91b-470c-b906-9d2266b692da', 21: '27d64dee-d85e-48dc-ad6d-8077445cd946',
     24: 'fc40c99a-be0a-42f4-a483-1e939db275c2', 280: 'bb285952-7e52-4a07-a312-d0a1ed91a9ac'}
ORL = ZoneInfo('America/New_York')
API = 'https://api.themeparks.wiki/v1/entity/'


def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'RadarOrlando/1.0'}), timeout=40) as f:
        return json.load(f)


def norm(t):
    return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', str(t).lower()).encode('ascii', 'ignore').decode()).strip()


def hm(t):
    return t[11:16] if isinstance(t, str) else ''


def usd(x):
    return ((x or {}).get('amount') or 0) / 100


def horario(sch, hoje):
    h = {'abre': '', 'fecha': '', 'early': '', 'evento': '', 'll': []}
    for s in sch:
        if s.get('date') != hoje:
            continue
        a, f, d = hm(s.get('openingTime')), hm(s.get('closingTime')), s.get('description') or ''
        if s.get('type') == 'OPERATING':
            h['abre'], h['fecha'] = a, f
            h['ll'] = [{'nome': c.get('name', ''), 'preco': usd(c['price']), 'disp': bool(c.get('available'))} for c in s.get('purchases', []) if c.get('price')]
        elif 'Early' in d:
            h['early'] = a
        elif s.get('type') == 'TICKETED_EVENT':
            h['evento'] = f"{d or 'Evento'} {a}–{f}"
    return h


def item(x, areas, agora):
    q = x.get('queue') or {}
    w = (q.get('STANDBY') or {}).get('waitTime')
    i = {'id': x['id'], 'nome': x['name'], 'area': areas.get(norm(x['name']), ''), 'aberto': x.get('status') == 'OPERATING',
         'min': w if isinstance(w, int) else 0, 'status': x.get('status') or ''}
    if (q.get('SINGLE_RIDER') or {}).get('waitTime') is not None:
        i['sr'] = q['SINGLE_RIDER']['waitTime']
    r = q.get('RETURN_TIME') or q.get('PAID_RETURN_TIME')
    if r and r.get('state') == 'AVAILABLE' and r.get('returnStart'):
        i['ll'] = hm(r['returnStart'])
    if (q.get('PAID_RETURN_TIME') or {}).get('price'):
        i['ll_preco'] = usd(q['PAID_RETURN_TIME']['price'])
    if (q.get('BOARDING_GROUP') or {}).get('allocationStatus'):
        i['fv'] = q['BOARDING_GROUP']['allocationStatus']
    prev = [[hm(f['time']), f['waitTime']] for f in x.get('forecast') or [] if f.get('time', '')[:13] >= agora.strftime('%Y-%m-%dT%H')]
    if prev:
        i['prev'] = prev[:8]
    return i


def main(pasta):
    os.makedirs(pasta, exist_ok=True)
    agora, ok = datetime.now(ORL), 0
    for n, tid in P.items():
        try:
            live = get(f'{API}{tid}/live').get('liveData', [])
            sch = get(f'{API}{tid}/schedule').get('schedule', [])
        except Exception as e:
            print('falhou', n, e, file=sys.stderr)
            continue
        areas = {}
        try:
            for l in get(f'https://queue-times.com/parks/{n}/queue_times.json').get('lands', []):
                areas.update({norm(r['name']): l['name'] for r in l.get('rides', [])})
        except Exception as e:
            print('sem áreas', n, e, file=sys.stderr)
        itens = [item(x, areas, agora) for x in live if x.get('entityType') == 'ATTRACTION']
        if not itens:
            continue
        doc = {'atualizado': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'fonte': 'ThemeParks.wiki + Queue-Times.com',
               'horario': horario(sch, agora.strftime('%Y-%m-%d')), 'itens': itens}
        with open(os.path.join(pasta, f'p{n}.json'), 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        ok += 1
        print(f'p{n}', len(itens), 'atrações,', sum(i['aberto'] for i in itens), 'abertas')
    print('parques:', ok)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
