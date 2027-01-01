"""ACE Radar Invest: coleta imobiliária diária, validação e relatório autônomo.

Mantém as fontes e o esquema do mercado.py. Não depende de ChatGPT/Claude.
A atualização diária é da verificação; séries mensais preservam mês de referência.
"""
import datetime
import json
import pathlib
import subprocess
import sys
import tempfile

GRUPOS = ("casas", "condos", "aluguel", "estoque", "alvaras")


def ler(path):
    p = pathlib.Path(path)
    if not p.is_file():
        return {}
    obj = json.loads(p.read_text(encoding="utf-8"))
    return obj if isinstance(obj, dict) else {}


def gravar(path, dados):
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=p.parent,
                                     prefix=".ace-", suffix=".json", delete=False) as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
        f.write("\n")
        tmp = pathlib.Path(f.name)
    tmp.replace(p)


def referencia(registro):
    if isinstance(registro, dict):
        return str(registro.get("mes") or registro.get("ate") or "")
    return ""


def mes_mais_recente(bloco):
    return max((referencia(v) for v in bloco.values() if isinstance(v, dict)), default="")


def mesclar(anterior, recebido, horario):
    """Não substitui séries verificadas por uma coleta parcial ou mais antiga."""
    result = dict(anterior)
    situacao = {}
    alguma_fonte_ok = False
    for grupo in GRUPOS:
        antigo = anterior.get(grupo) if isinstance(anterior.get(grupo), dict) else {}
        novo = recebido.get(grupo) if isinstance(recebido.get(grupo), dict) else {}
        suficiente = bool(novo) and (not antigo or len(novo) >= max(1, int(len(antigo) * 0.7)))
        if not suficiente:
            result[grupo] = antigo
            situacao[grupo] = {"status": "preservado" if antigo else "indisponivel",
                              "itens": len(antigo), "referencia": mes_mais_recente(antigo)}
            continue
        consol = dict(antigo)
        aceitos = 0
        for chave, atual in novo.items():
            prev = antigo.get(chave)
            if not isinstance(atual, dict):
                continue
            if prev and referencia(prev) and referencia(atual) and referencia(atual) < referencia(prev):
                continue
            consol[chave] = atual
            aceitos += 1
        result[grupo] = consol
        alguma_fonte_ok = alguma_fonte_ok or aceitos > 0
        situacao[grupo] = {"status": "atualizado" if aceitos == len(novo) else "parcial",
                          "itens": len(consol), "recebidos": aceitos,
                          "referencia": mes_mais_recente(consol)}
    result["fontes"] = recebido.get("fontes") or anterior.get("fontes", {})
    if "backtest" in anterior:
        result["backtest"] = anterior["backtest"]
    result["atualizado"] = horario[:10] if alguma_fonte_ok else anterior.get("atualizado")
    result["ace_coleta"] = {"checado_em_utc": horario, "fontes": situacao,
                            "alguma_fonte_atualizada": alguma_fonte_ok,
                            "aviso": "Data de checagem NÃO é a data de referência das séries mensais."}
    return result


def relatorio(dados, horario):
    casas = dados.get("casas") or {}
    condos = dados.get("condos") or {}
    estoque = dados.get("estoque") or {}
    variacoes = sorted(
        ((cidade, v.get("v1"), v.get("valor"), v.get("mes"))
         for cidade, v in casas.items()
         if isinstance(v, dict) and isinstance(v.get("v1"), (int, float))),
        key=lambda x: x[1]
    )
    quedas = [{"cidade": c, "variacao_12m_pct": p, "valor_tipico_usd": v, "mes": m}
              for c, p, v, m in variacoes[:5]]
    altas = [{"cidade": c, "variacao_12m_pct": p, "valor_tipico_usd": v, "mes": m}
             for c, p, v, m in variacoes[-5:][::-1]]
    return {
        "motor": "ACE interno deterministico v1",
        "gerado_em_utc": horario,
        "natureza": "Relatorio descritivo; nao e recomendacao de investimento nem previsao.",
        "atualizacao": dados.get("ace_coleta", {}),
        "imoveis": {"cidades_casas": len(casas), "cidades_condos": len(condos),
                   "condados_estoque": len(estoque),
                   "cidades_com_valor_em_queda_12m": sum(p < 0 for _, p, _, _ in variacoes),
                   "cidades_com_valor_em_alta_12m": sum(p > 0 for _, p, _, _ in variacoes),
                   "maiores_quedas_12m": quedas, "maiores_altas_12m": altas,
                   "estoque_por_condado": [
                       {"condado": c, "mes": v.get("mes"), "ativos": v.get("ativos"),
                        "dias_mercado": v.get("dias"), "reducao_preco_pct": v.get("reduz_pct")}
                       for c, v in sorted(estoque.items()) if isinstance(v, dict)]},
        "observacoes": [
            "Valor tipico (ZHVI) nao e preco de transacao ou cotacao de um imovel especifico.",
            "Indicadores Zillow e Realtor.com podem ter frequencia mensal ou semanal.",
            "Verifique zoneamento, HOA, seguro, impostos, licencas e custos antes de avaliar retornos.",
            "Sem previsoes de ocupacao ou rentabilidade geradas sem dados verificados."
        ],
        "fontes": dados.get("fontes", {})
    }


def executar(destino, destino_relatorio):
    agora = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    anterior = ler(destino)
    with tempfile.TemporaryDirectory(prefix="ace-mercado-") as td:
        staging = pathlib.Path(td) / "mercado.json"
        subprocess.run([sys.executable, "-I", "mercado.py", str(staging)],
                       check=True, timeout=2100)
        recebido = ler(staging)
    if not isinstance(recebido.get("casas"), dict) and not isinstance(recebido.get("estoque"), dict):
        raise RuntimeError("Coleta sem estrutura imobiliaria valida")
    atualizado = mesclar(anterior, recebido, agora)
    if not any(atualizado.get(g) for g in GRUPOS):
        raise RuntimeError("Nenhuma fonte imobiliaria verificavel")
    gravar(destino, atualizado)
    gravar(destino_relatorio, relatorio(atualizado, agora))
    print("ACE imobiliario", agora, "fontes:",
          {g: atualizado["ace_coleta"]["fontes"][g]["status"] for g in GRUPOS})


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Uso: python3 -I ace_imoveis.py mercado/mercado.json mercado/ace_diario.json")
    executar(sys.argv[1], sys.argv[2])
