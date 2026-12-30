"""Mercado imobiliário da região de Orlando para o Radar Invest (só dados públicos e agregados).
Fontes: Zillow Research (ZHVI e ZORI por cidade), Realtor.com Research (estoque por condado),
Census Building Permits Survey (alvarás de novas moradias por condado).
Uso: python3 -I mercado.py mercado/mercado.json"""
import csv, io, json, sys, gzip, datetime, urllib.request

UA = {'User-Agent': 'RadarOrlando/1.0 (pesquisa de mercado)'}
CID = ['Orlando', 'Kissimmee', 'Davenport', 'Clermont', 'Winter Garden', 'Celebration', 'Saint Cloud', 'St. Cloud',
       'Sanford', 'Lakeland', 'Haines City', 'Poinciana', 'Windermere', 'Winter Park', 'Ocoee', 'Apopka', 'Four Corners',
       'Minneola', 'Groveland', 'Lake Nona', 'Horizon West', 'Champions Gate', 'ChampionsGate', 'Reunion', 'Winter Haven']
CNT = {'12095': 'Orange', '12097': 'Osceola', '12105': 'Polk', '12069': 'Lake', '12117': 'Seminole'}


def baixa(u, gz=False):
    b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
    if gz or u.endswith('.gz'):
        b = gzip.decompress(b)
    return b.decode('utf-8', 'replace')


def num(x):
    try:
        return float(x)
    except Exception:
        return None


def var(serie, meses):
    v = [x for x in serie if x[1] is not None]
    if len(v) <= meses:
        return None
    a, b = v[-1 - meses][1], v[-1][1]
    return round((b / a - 1) * 100, 1) if a else None


def zillow(nome, arq):
    out = {}
    try:
        txt = baixa('https://files.zillowstatic.com/research/public_csvs/' + arq)
    except Exception as e:
        print('zillow falhou', nome, e, file=sys.stderr)
        return out
    r = csv.reader(io.StringIO(txt))
    cab = next(r)
    datas = [i for i, c in enumerate(cab) if c[:2] == '20']
    iS, iN = cab.index('State'), cab.index('RegionName')
    for row in r:
        if row[iS] != 'FL' or row[iN] not in CID:
            continue
        s = [(cab[i][:7], num(row[i])) for i in datas]
        v = [x for x in s if x[1] is not None]
        if not v:
            continue
        nm = 'St. Cloud' if row[iN] == 'Saint Cloud' else row[iN]
        out[nm] = {'mes': v[-1][0], 'valor': round(v[-1][1]), 'v1': var(s, 12), 'v3': var(s, 36), 'v5': var(s, 60),
                   'serie': [[d, round(x)] for d, x in v[-61:][::3]]}
    print('zillow', nome, len(out), file=sys.stderr)
    return out


def realtor():
    out = {}
    try:
        txt = baixa('https://econdata.s3-us-west-2.amazonaws.com/Reports/Core/RDC_Inventory_Core_Metrics_County_History.csv')
    except Exception as e:
        print('realtor falhou', e, file=sys.stderr)
        return out
    for row in csv.DictReader(io.StringIO(txt)):
        f = str(row.get('county_fips', '')).zfill(5)
        if f not in CNT:
            continue
        m = row.get('month_date_yyyymm', '')
        o = out.setdefault(CNT[f], [])
        o.append({'mes': m[:4] + '-' + m[4:6], 'preco': num(row.get('median_listing_price')), 'ativos': num(row.get('active_listing_count')),
                  'dias': num(row.get('median_days_on_market')), 'reduz': num(row.get('price_reduced_share')),
                  'novos': num(row.get('new_listing_count')), 'pend': num(row.get('pending_ratio'))})
    res = {}
    for k, L in out.items():
        L.sort(key=lambda x: x['mes'])
        a, ano = L[-1], next((x for x in L if x['mes'] == str(int(L[-1]['mes'][:4]) - 1) + L[-1]['mes'][4:]), None)
        res[k] = {'mes': a['mes'], 'preco': a['preco'], 'ativos': a['ativos'], 'dias': a['dias'],
                  'reduz_pct': round(a['reduz'] * 100, 1) if a['reduz'] is not None and a['reduz'] <= 1 else a['reduz'],
                  'ativos_v1': round((a['ativos'] / ano['ativos'] - 1) * 100, 1) if ano and ano['ativos'] and a['ativos'] else None,
                  'preco_v1': round((a['preco'] / ano['preco'] - 1) * 100, 1) if ano and ano['preco'] and a['preco'] else None,
                  'dias_ano': ano['dias'] if ano else None}
    print('realtor', len(res), file=sys.stderr)
    return res


def alvaras():
    hoje = datetime.date.today()
    res, meses = {}, []
    for k in range(1, 16):
        y, m = hoje.year, hoje.month - k
        while m <= 0:
            m += 12; y -= 1
        u = f'https://www2.census.gov/econ/bps/County/co{str(y)[2:]}{m:02d}c.txt'
        try:
            txt = baixa(u)
        except Exception:
            continue
        linhas = [l for l in txt.splitlines() if l[:1].isdigit()]
        achou = False
        for l in linhas:
            c = [x.strip() for x in l.split(',')]
            if len(c) < 18 or c[1] != '12':
                continue
            f = '12' + c[2].zfill(3)
            if f not in CNT:
                continue
            try:
                uni1, tot = int(c[7]), int(c[7]) + int(c[10]) + int(c[13]) + int(c[16])
            except Exception:
                continue
            res.setdefault(CNT[f], []).append([f'{y}-{m:02d}', uni1, tot])
            achou = True
        if achou:
            meses.append(f'{y}-{m:02d}')
        if len(meses) >= 12:
            break
    out = {k: {'meses': len(v), 'ate': max(x[0] for x in v), 'casas_12m': sum(x[1] for x in v), 'unidades_12m': sum(x[2] for x in v),
               'serie': sorted(v)} for k, v in res.items()}
    print('alvaras', {k: v['unidades_12m'] for k, v in out.items()}, file=sys.stderr)
    return out


doc = {'atualizado': datetime.date.today().isoformat(),
       'fontes': {'valor': 'Zillow Home Value Index (ZHVI), Zillow Research', 'aluguel': 'Zillow Observed Rent Index (ZORI), Zillow Research',
                  'estoque': 'Realtor.com Research, métricas de estoque por condado', 'alvaras': 'U.S. Census Bureau, Building Permits Survey'},
       'casas': zillow('casas', 'zhvi/City_zhvi_uc_sfr_tier_0.33_0.67_sm_sa_month.csv'),
       'condos': zillow('condos', 'zhvi/City_zhvi_uc_condo_tier_0.33_0.67_sm_sa_month.csv'),
       'aluguel': zillow('aluguel', 'zori/City_zori_uc_sfrcondomfr_sm_month.csv'),
       'estoque': realtor(), 'alvaras': alvaras()}
if not (doc['casas'] or doc['estoque']):
    sys.exit('nenhuma fonte respondeu')
json.dump(doc, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', {k: len(v) for k, v in doc.items() if isinstance(v, dict)})
