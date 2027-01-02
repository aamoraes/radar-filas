"""Histórico de filas do Radar: mede todos os parques a cada 5 minutos, por várias horas na mesma execução.

Grava cada leitura com data e hora (nada é somado entre dias):
  historico/atracoes.json             número da atração -> parque, nome, área
  historico/AAAA/MM/DD/dia.json       horário do parque, eventos e preços de fura-fila do dia
  historico/AAAA/MM/DD/HH.json        leituras daquela hora (horário de Orlando) e clima
Nas leituras, o número é a espera em minutos e -1 é atração fechada. Atração sem dado recente fica de fora.
Mantém também dados/espera.json (média por hora), que o site já usa.

Uso: python3 -I medir.py [--minutos 320] [--intervalo 300] [--sem-commit]"""
import json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ORL = ZoneInfo('America/New_York')
# sigla: (número na Queue-Times, id na ThemeParks.wiki)
PARQUES = {
    'MK': (6, '75ea578a-adc8-4116-a54d-dccb60765ef9'), 'EP': (5, '47f90d2c-e191-4239-a466-5892ef59a88b'),
    'HS': (7, '288747d1-8b4f-4a64-867e-ea7c9b27bad8'), 'AK': (8, '1c84a229-8862-4648-9c71-378ddd2c7693'),
    'US': (65, 'eb3f4560-2383-4a36-9152-6b3e5ed6bc57'), 'IOA': (64, '267615cc-8943-4c2a-ae2c-5da728ca591f'),
    'EPIC': (334, '12dbb85b-265f-44e6-bccf-f1faa17211fc'), 'VB': (67, 'fe78a026-b91b-470c-b906-9d2266b692da'),
    'SW': (21, '27d64dee-d85e-48dc-ad6d-8077445cd946'), 'BG': (24, 'fc40c99a-be0a-42f4-a483-1e939db275c2'),
    'LL': (280, 'bb285952-7e52-4a07-a312-d0a1ed91a9ac')}
NO_SITE = ('MK', 'EP', 'HS', 'AK', 'US', 'IOA', 'EPIC')  # os que entram em dados/espera.json
H0, H1 = 7, 23        # mede das 7h às 23h59 de Orlando
VELHO = timedelta(minutes=45)
ESPERA = 'dados/espera.json'


def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'RadarOrlando/1.0'})
    with urllib.request.urlopen(r, timeout=30) as f:
        return json.load(f)


def ler(p, padrao):
    if not os.path.exists(p):
        return padrao
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def gravar(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def pasta(t):
    return t.strftime('historico/%Y/%m/%d')


def clima():
    """Última observação do aeroporto de Orlando (Serviço Nacional de Meteorologia dos EUA)."""
    try:
        p = get('https://api.weather.gov/stations/KMCO/observations/latest')['properties']
        c = (p.get('temperature') or {}).get('value')
        return {'quando': p.get('timestamp'), 'c': round(c, 1) if c is not None else None, 'tempo': p.get('textDescription') or ''}
    except Exception as e:
        print('clima falhou:', e, file=sys.stderr)
        return None


def calendario(t):
    """Horário, eventos e fura-fila do dia, por parque. Refaz só o que ainda falta."""
    arq = pasta(t) + '/dia.json'
    d = ler(arq, {'v': 1, 'data': t.strftime('%Y-%m-%d'), 'fonte': 'ThemeParks.wiki', 'parques': {}})
    falta = [k for k in PARQUES if k not in d['parques']]
    for k in falta:
        try:
            sch = get(f'https://api.themeparks.wiki/v1/entity/{PARQUES[k][1]}/schedule').get('schedule', [])
        except Exception as e:
            print('calendário falhou:', k, e, file=sys.stderr)
            continue
        d['parques'][k] = [{'tipo': s.get('type'), 'desc': s.get('description') or '', 'abre': s.get('openingTime'), 'fecha': s.get('closingTime'),
                            'compras': [{'nome': c.get('name'), 'usd': c['price'].get('amount', 0) / 100, 'disp': bool(c.get('available'))}
                                        for c in s.get('purchases', []) if c.get('price')]}
                           for s in sch if s.get('date') == d['data']]
    if falta:
        gravar(arq, d)


def medir(t):
    """Uma volta por todos os parques: {sigla: {número: espera}} e atualização dos nomes."""
    nomes = ler('historico/atracoes.json', {})
    antes = json.dumps(nomes, sort_keys=True)
    volta, agora = {}, datetime.now(timezone.utc)
    for k, (num, _) in PARQUES.items():
        try:
            js = get(f'https://queue-times.com/parks/{num}/queue_times.json')
        except Exception as e:
            print('falhou:', k, e, file=sys.stderr)
            continue
        m = {}
        for area, x in [(l['name'], r) for l in js.get('lands', []) for r in l.get('rides', [])] + [('', r) for r in js.get('rides', [])]:
            nomes[str(x['id'])] = [k, x['name'], area]
            if not x.get('last_updated') or agora - datetime.fromisoformat(x['last_updated'].replace('Z', '+00:00')) > VELHO:
                continue
            m[str(x['id'])] = int(x.get('wait_time') or 0) if x.get('is_open') else -1
        if m:
            volta[k] = m
    if json.dumps(nomes, sort_keys=True) != antes:
        gravar('historico/atracoes.json', nomes)
    if volta:
        arq = pasta(t) + t.strftime('/%H.json')
        h = ler(arq, None) or {'v': 1, 'fonte': 'Queue-Times.com', 'clima': clima(), 'leituras': []}
        h['leituras'].append([t.isoformat(timespec='minutes'), volta])
        gravar(arq, h)
        somar(t, volta, nomes)
    return volta


def somar(t, volta, nomes):
    """Mantém a média por hora no formato que o site já lê."""
    d = ler(ESPERA, {'v': 1, 'desde': None, 'dias': [], 'parques': {}})
    for k in NO_SITE:
        pq = d['parques'].setdefault(k, {})
        for i, w in volta.get(k, {}).items():
            if w < 0:
                continue
            a = pq.setdefault(nomes[i][1], {'l': nomes[i][2], 's': [0] * (H1 - H0 + 1), 'c': [0] * (H1 - H0 + 1)})
            a['s'][t.hour - H0] += w
            a['c'][t.hour - H0] += 1
    hoje = t.strftime('%Y-%m-%d')
    if hoje not in d['dias']:
        d['dias'] = (d['dias'] + [hoje])[-400:]
    d['desde'] = d.get('desde') or hoje
    d['ult'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    d['fonte'] = 'Queue-Times.com'
    gravar(ESPERA, d)


def salvar():
    r = subprocess.run(['./salvar.sh', 'historico', ESPERA], env={**os.environ, 'ROBO': 'Filas'})
    if r.returncode:
        print('commit falhou; tento de novo na próxima hora', file=sys.stderr)
    return r.returncode == 0


def opcao(nome, padrao):
    return int(sys.argv[sys.argv.index(nome) + 1]) if nome in sys.argv else padrao


def main():
    minutos, passo, commit = opcao('--minutos', 320), opcao('--intervalo', 300), '--sem-commit' not in sys.argv
    fim = time.time() + minutos * 60
    t = datetime.now(ORL)
    if t.hour < H0:  # ainda de madrugada: espera abrir, se couber nesta execução
        s = (t.replace(hour=H0, minute=0, second=0, microsecond=0) - t).total_seconds()
        if time.time() + s >= fim:
            print('fora do horário dos parques')
            return 0
        time.sleep(s)
    voltas, hora, ok = 0, datetime.now(ORL).strftime('%d%H'), True
    while True:
        ini = time.time()
        t = datetime.now(ORL)
        if t.hour < H0:  # passou da meia-noite
            break
        if t.strftime('%d%H') != hora:  # hora fechada: grava no repositório
            hora = t.strftime('%d%H')
            if commit:
                ok = salvar()
        try:
            calendario(t)
            v = medir(t)
            voltas += bool(v)
            print(t.strftime('%H:%M'), {k: len(x) for k, x in v.items()}, flush=True)
        except Exception as e:
            print('volta falhou:', repr(e), file=sys.stderr, flush=True)
        prox = ini + passo
        if prox >= fim:
            break
        time.sleep(max(0, prox - time.time()))
    if commit:
        ok = salvar()
    print('voltas com dados:', voltas)
    return 0 if ok and voltas else 1


if __name__ == '__main__':
    sys.exit(main())
