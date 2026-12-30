"""Coleta de esperas do Radar: soma a espera atual de cada atração no balde da hora de Orlando.
Uso: python3 -I qt_coleta.py anterior.json saida.json   (anterior.json pode não existir)"""
import json, sys, os, urllib.request
from datetime import datetime, timezone, timedelta

P = {'MK': 6, 'EP': 5, 'HS': 7, 'AK': 8, 'US': 65, 'IOA': 64, 'EPIC': 334}
H0, H1 = 7, 23  # baldes de 07h a 23h (17 posições)


def orl(ts):
    d = datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone(timezone.utc)
    # horário de Orlando: EDT (UTC-4) do 2º domingo de março ao 1º domingo de novembro, senão EST (UTC-5)
    y = d.year
    mar = datetime(y, 3, 8, 7, tzinfo=timezone.utc); mar += timedelta(days=(6 - mar.weekday()) % 7)
    nov = datetime(y, 11, 1, 6, tzinfo=timezone.utc); nov += timedelta(days=(6 - nov.weekday()) % 7)
    return d + timedelta(hours=-4 if mar <= d < nov else -5)


ant = {}
if os.path.exists(sys.argv[1]):
    try:
        ant = json.load(open(sys.argv[1]))
    except Exception:
        ant = {}
doc = {'v': 1, 'desde': ant.get('desde'), 'dias': ant.get('dias', []), 'parques': ant.get('parques', {})}
hoje = None
novos = 0
for pk, pid in P.items():
    try:
        r = urllib.request.Request(f'https://queue-times.com/parks/{pid}/queue_times.json', headers={'User-Agent': 'RadarOrlando/1.0'})
        js = json.load(urllib.request.urlopen(r, timeout=30))
    except Exception as e:
        print('falhou', pk, e, file=sys.stderr); continue
    pq = doc['parques'].setdefault(pk, {})
    rides = [(l['name'], x) for l in js.get('lands', []) for x in l.get('rides', [])] + [('', x) for x in js.get('rides', [])]
    for land, x in rides:
        if not x.get('is_open') or not x.get('last_updated'):
            continue
        t = orl(x['last_updated'])
        if t < datetime.now(timezone.utc) - timedelta(hours=7):  # dado velho, parque fechado
            continue
        h = t.hour
        if not (H0 <= h <= H1):
            continue
        a = pq.setdefault(x['name'], {'l': land, 's': [0] * (H1 - H0 + 1), 'c': [0] * (H1 - H0 + 1)})
        a['s'][h - H0] += int(x.get('wait_time') or 0)
        a['c'][h - H0] += 1
        novos += 1
        hoje = t.strftime('%Y-%m-%d')
if hoje:
    if hoje not in doc['dias']:
        doc['dias'].append(hoje)
    doc['desde'] = doc['desde'] or hoje
doc['dias'] = doc['dias'][-400:]
doc['ult'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
doc['fonte'] = 'Queue-Times.com'
json.dump(doc, open(sys.argv[2], 'w'), ensure_ascii=False, separators=(',', ':'))
print('amostras novas:', novos, '| dias:', len(doc['dias']), '| bytes:', os.path.getsize(sys.argv[2]))
