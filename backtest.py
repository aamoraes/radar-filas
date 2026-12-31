"""Teste no passado do ACE (Radar Invest): qual a chance de o valor típico cair mais de 5% em 12 meses?
Usa o histórico mensal do Zillow ZHVI de todas as cidades da Flórida, treina um modelo logístico simples
com sinais que existiam em cada data (sem olhar o futuro), testa ano a ano fora da amostra e mede a calibração.
Uso: python3 -I backtest.py mercado/mercado.json   (grava a chave "backtest" no arquivo e mercado/backtest.json)"""
import csv, io, json, sys, math, datetime, urllib.request
import numpy as np

UA = {'User-Agent': 'RadarOrlando/1.0 (pesquisa de mercado)'}
URL = 'https://files.zillowstatic.com/research/public_csvs/zhvi/City_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv'
QUEDA = -0.05


def num(x):
    try:
        return float(x)
    except Exception:
        return None


def series():
    txt = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=300).read().decode('utf-8', 'replace')
    r = csv.reader(io.StringIO(txt))
    cab = next(r)
    datas = [i for i, c in enumerate(cab) if c[:2] in ('19', '20')]
    iS, iN = cab.index('State'), cab.index('RegionName')
    out = {}
    for row in r:
        if row[iS] != 'FL':
            continue
        s = [(cab[i][:7], num(row[i])) for i in datas]
        out[row[iN]] = s
    return out


def feats(v, t):
    """sinais disponíveis no mês t (índice), só com dados até t"""
    if t < 36 or any(v[k] is None for k in range(t - 36, t + 1)):
        return None
    m3 = v[t] / v[t - 3] - 1
    m12 = v[t] / v[t - 12] - 1
    m36 = (v[t] / v[t - 36]) ** (1 / 3) - 1
    pico = max(v[t - 36:t + 1])
    dd = v[t] / pico - 1
    ch = [v[k] / v[k - 1] - 1 for k in range(t - 23, t + 1)]
    mu = sum(ch) / len(ch)
    vol = math.sqrt(sum((c - mu) ** 2 for c in ch) / len(ch)) * math.sqrt(12)
    return [m3 * 4, m12, m36, dd, vol]


NOMES = ['momento de 3 meses (anualizado)', 'variação de 12 meses', 'tendência de 3 anos (ao ano)', 'distância do pico de 3 anos', 'volatilidade', 'variação mediana do estado em 12 meses', 'parcela de cidades da Flórida em queda']


def logit_fit(X, y, it=300, lr=0.5, l2=1e-3):
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(Z @ w, -30, 30)))
        g = Z.T @ (p - y) / len(y)
        g[1:] += l2 * w[1:]
        w -= lr * g
    return {'w': w.tolist(), 'mu': mu.tolist(), 'sd': sd.tolist()}


def pred(m, x):
    z = [(x[j] - m['mu'][j]) / m['sd'][j] for j in range(len(x))]
    s = m['w'][0] + sum(a * b for a, b in zip(m['w'][1:], z))
    return 1 / (1 + math.exp(-max(-30, min(30, s))))


def auc(ps, ys):
    pos = [p for p, y in zip(ps, ys) if y]
    neg = [p for p, y in zip(ps, ys) if not y]
    if not pos or not neg:
        return None
    o = sorted([(p, 1) for p in pos] + [(p, 0) for p in neg])
    r, rank_sum, i = 0, 0.0, 0
    while i < len(o):
        j = i
        while j < len(o) and o[j][0] == o[i][0]:
            j += 1
        avg = (i + j + 1) / 2
        rank_sum += avg * sum(1 for k in range(i, j) if o[k][1])
        i = j
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def main():
    arq = sys.argv[1]
    S = series()
    meses = [d for d, _ in next(iter(S.values()))]
    obs = []  # (ano, cidade, x, y)
    # sinais do estado inteiro em cada mês (quedas costumam ser sistêmicas)
    V = {c: [x for _, x in s] for c, s in S.items()}
    est = {}
    for t in range(12, len(meses)):
        m12 = sorted(v[t] / v[t - 12] - 1 for v in V.values() if v[t] and v[t - 12])
        n3 = [1 if v[t] < v[t - 3] else 0 for v in V.values() if v[t] and v[t - 3]]
        if m12 and n3:
            est[t] = [m12[len(m12) // 2], sum(n3) / len(n3)]
    for c, v in V.items():
        for t in range(36, len(v) - 12, 3):  # trimestral, para reduzir sobreposição
            f = feats(v, t)
            if f is None or v[t + 12] is None or t not in est:
                continue
            obs.append((int(meses[t][:4]), c, f + est[t], 1 if v[t + 12] / v[t] - 1 < QUEDA else 0))
    anos = sorted({o[0] for o in obs})
    oos_p, oos_y = [], []
    for A in anos:
        if A < 2008:
            continue
        tr = [o for o in obs if o[0] < A - 1]  # deixa 1 ano de folga: o resultado de A-1 só se conhece em A
        te = [o for o in obs if o[0] == A]
        if len(tr) < 500 or not te:
            continue
        m = logit_fit([o[2] for o in tr], [o[3] for o in tr])
        oos_p += [pred(m, o[2]) for o in te]
        oos_y += [o[3] for o in te]
    base = sum(oos_y) / len(oos_y)
    brier = sum((p - y) ** 2 for p, y in zip(oos_p, oos_y)) / len(oos_y)
    brier0 = sum((base - y) ** 2 for y in oos_y) / len(oos_y)
    faixas = [0, .05, .1, .2, .3, .5, .7, 1.01]
    cal = []
    for a, b in zip(faixas, faixas[1:]):
        g = [(p, y) for p, y in zip(oos_p, oos_y) if a <= p < b]
        if len(g) >= 30:
            cal.append({'de': a, 'ate': min(b, 1), 'prev': round(sum(p for p, _ in g) / len(g), 3), 'real': round(sum(y for _, y in g) / len(g), 3), 'n': len(g)})
    final = logit_fit([o[2] for o in obs], [o[3] for o in obs], it=400)
    alvo = {'Saint Cloud': 'St. Cloud'}
    CID = ['Orlando', 'Kissimmee', 'Davenport', 'Clermont', 'Winter Garden', 'Celebration', 'Saint Cloud', 'Lakeland', 'Haines City',
           'Poinciana', 'Windermere', 'Minneola', 'Four Corners', 'Champions Gate', 'ChampionsGate', 'Reunion', 'Winter Haven', 'Sanford', 'Ocoee', 'Apopka', 'Groveland']
    cid = {}
    for c in CID:
        s = S.get(c)
        if not s:
            continue
        v = [x for _, x in s]
        t = max(i for i, x in enumerate(v) if x is not None)
        f = feats(v, t)
        tt = max(k for k in est if k <= t) if est else None
        if f and tt is not None:
            f = f + est[tt]
            cid[alvo.get(c, c)] = {'p': round(pred(final, f), 3), 'mes': meses[t]}
    w = final['w']
    res = {'atualizado': str(datetime.date.today()), 'evento': 'valor típico cair mais de 5% nos 12 meses seguintes',
           'fonte': 'Zillow ZHVI mensal, todas as cidades da Flórida', 'cidades_fl': len(S), 'obs': len(obs), 'teste_obs': len(oos_y),
           'periodo': [meses[36], meses[-13]], 'anos_teste': [a for a in anos if a >= 2008],
           'taxa_base': round(base, 3), 'brier': round(brier, 4), 'brier_base': round(brier0, 4),
           'habilidade': round(1 - brier / brier0, 3) if brier0 else None, 'auc': round(auc(oos_p, oos_y) or 0, 3),
           'calibracao': cal, 'pesos': [{'sinal': n, 'peso': round(x, 3)} for n, x in zip(NOMES, w[1:])], 'cidades': cid}
    json.dump(res, open('mercado/backtest.json', 'w'), ensure_ascii=False, indent=1)
    try:
        M = json.load(open(arq))
        M['backtest'] = res
        json.dump(M, open(arq, 'w'), ensure_ascii=False, separators=(',', ':'))
    except Exception as e:
        print('não juntei no mercado.json', e, file=sys.stderr)
    print('backtest', len(obs), 'obs; AUC', res['auc'], 'habilidade', res['habilidade'], file=sys.stderr)


if __name__ == '__main__':
    main()
