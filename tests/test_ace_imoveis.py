"""Testes locais sem rede: python3 -m unittest discover -s tests -v."""
import unittest

from ace_imoveis import mesclar, relatorio


class TestAceImoveis(unittest.TestCase):
    def test_preserva_fonte_que_falhou(self):
        old = {"casas": {"Orlando": {"mes": "2026-11", "valor": 390000, "v1": -1}},
               "estoque": {"Orange": {"mes": "2026-11", "ativos": 1000}}}
        atual = mesclar(old, {"casas": {}, "estoque": {}}, "2027-01-01T12:00:00+00:00")
        self.assertEqual(atual["casas"]["Orlando"]["valor"], 390000)
        self.assertEqual(atual["ace_coleta"]["fontes"]["casas"]["status"], "preservado")

    def test_nao_aceita_serie_mais_antiga(self):
        old = {"casas": {"Orlando": {"mes": "2026-11", "valor": 390000}}}
        cur = {"casas": {"Orlando": {"mes": "2026-10", "valor": 400000}}}
        atual = mesclar(old, cur, "2027-01-01T12:00:00+00:00")
        self.assertEqual(atual["casas"]["Orlando"]["valor"], 390000)

    def test_relatorio_sem_inventar_probabilidades(self):
        data = {"casas": {"Orlando": {"mes": "2026-11", "valor": 390000, "v1": -2}},
                "estoque": {"Orange": {"mes": "2026-11", "ativos": 100}}}
        out = relatorio(data, "2027-01-01T12:00:00+00:00")
        self.assertEqual(out["imoveis"]["cidades_com_valor_em_queda_12m"], 1)
        self.assertEqual(out["imoveis"]["maiores_quedas_12m"][0]["cidade"], "Orlando")


if __name__ == "__main__":
    unittest.main()
