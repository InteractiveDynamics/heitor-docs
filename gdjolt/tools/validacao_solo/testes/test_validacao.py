"""python3 -m unittest discover -s tools/validacao_solo/testes   (de gdjolt/)"""
import csv
import json
import math
import os
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import ler_figuras as lf
import refazer as rf
import solo as sl


class Conversao(unittest.TestCase):
    def test_reece_e_bekker_dao_a_mesma_pressao(self):
        ks, b, n = 4.2e5, 0.15, 1.23
        k = sl.kphi_de_reece(ks, b, n)
        for z in (0.001, 0.01, 0.04):
            self.assertAlmostEqual(k * z ** n / (ks * (z / b) ** n), 1, places=12)

    def test_valores_da_tabela(self):
        F = rf.fontes()
        self.assertAlmostEqual(sl.para_bekker(F["andy2"]["solo"], 0.15)["k_phi"] / 4.33e6, 1, places=2)
        self.assertAlmostEqual(sl.para_bekker(F["mer"]["solo"], 0.16)["k_phi"] / 1.20e7, 1, places=2)
        self.assertEqual(sl.para_bekker(F["yoshida"]["solo"], 0.1)["k_c"], 84200)

    def test_placa_recupera_o_solo_que_a_gerou(self):
        n, kc, kphi = 1.1, 3e3, 2e6
        pts = [(b, z, (kc / b + kphi) * z ** n) for b in (0.06, 0.116) for z in (0.001, 0.002, 0.003)]
        n2, k2 = sl.ajustar_placa(pts, 0.1)
        self.assertAlmostEqual(n2, n, places=9)
        self.assertAlmostEqual(k2 / (kc / 0.1 + kphi), 1, places=9)


class Leitura(unittest.TestCase):
    def test_eixo(self):
        f = lf.eixo(214.62, -10, 78.54, 50)
        self.assertAlmostEqual(f(214.62), -10)
        self.assertAlmostEqual(f(78.54), 50)
        self.assertAlmostEqual(f(191.94), 0, places=6)  # a marca do zero na figura está em 191,92

    def test_marcas_conhecidas_da_figura_do_mer(self):
        a, va, b, vb = lf.MER_Y["tracao"]
        self.assertAlmostEqual(lf.eixo(a, va, b, vb)(1919.5), 30, delta=0.2)

    def test_csv_tem_tres_fontes_com_incerteza(self):
        E = rf.ensaios()
        self.assertEqual({e["fonte"] for e in E}, {"yoshida", "andy2", "mer"})
        self.assertTrue(all(e["leitura"] > 0 and 0 <= e["patinacao"] < 1 for e in E))


class Erro(unittest.TestCase):
    def ponto(self, valor, modelo, g="tracao", desvio=1.0):
        return rf.erro_ponto({"valor": valor, "grandeza": g, "leitura": 0.1, "desvio": desvio}, modelo, 100.0)

    def test_sinal(self):
        self.assertEqual(self.ponto(20, 15)["erro"], -5)
        self.assertEqual(self.ponto(20, 15)["erro_pct"], -25)
        self.assertEqual(self.ponto(20, -5)["sinal_trocado"], 1)

    def test_perto_de_zero_nao_tem_percentual(self):
        self.assertEqual(self.ponto(4, 8)["erro_pct"], "")
        self.assertEqual(self.ponto(4, 8, g="afundamento")["erro_pct"], 100)

    def test_incerteza_soma_leitura_e_desvio(self):
        self.assertEqual(self.ponto(20, 21.05)["dentro_da_incerteza"], 1)
        self.assertEqual(self.ponto(20, 21.2)["dentro_da_incerteza"], 0)

    def test_regua(self):
        self.assertEqual(rf.veredito([10, 30, 90], 0, 3), "serve para número")
        self.assertEqual(rf.veredito([31, 45, 60], 0, 3), "serve para comparar")
        self.assertEqual(rf.veredito([61, 61, 61], 0, 3), "não serve")
        self.assertEqual(rf.veredito([1, 1, 1], 1, 3), "não serve")


class Conta(unittest.TestCase):
    def test_equilibrio_devolve_a_carga(self):
        q = sl.para_bekker(rf.fontes()["andy2"]["solo"], 0.15)
        z, dp, t = sl.equilibrio(66.2, [0.1, 0.6], 0.16, 0.15, q)
        W, _, _ = sl.forcas(z, [0.1, 0.6], 0.16, 0.15, q)
        for w in W:
            self.assertAlmostEqual(w / 66.2, 1, places=5)

    def test_sem_mudanca_o_ajuste_e_o_modelo(self):
        lk, lK = rf.mudar({}, [0.0, 0.0], 0.5)
        self.assertEqual((lk, lK), (0, 0))

    def test_ajuste_acha_o_solo_que_gerou_os_pontos(self):
        F, V = rf.fontes(), rf.variantes(rf.fontes())
        pts = [{"carga_N": 66.2, "patinacao": s, "grandeza": g, "valor": 1.0} for s in (0.1, 0.3, 0.6) for g in ("tracao", "afundamento")]
        certo = [math.log(0.5), math.log(2)]
        for p, y in zip(pts, rf.prever(F, V, "andy2", certo, pts)):
            p["valor"] = float(y)
        x = rf.ajustar(F, V, "andy2", pts, 2)
        self.assertAlmostEqual(math.exp(x[0]), 0.5, delta=0.01)
        self.assertAlmostEqual(math.exp(x[1]), 2, delta=0.03)


@unittest.skipUnless(os.path.exists(os.path.join(rf.RAIZ, "build/tools/rover_probe")), "compile o rover_probe")
class ComBanco(unittest.TestCase):
    def test_banco_bate_com_a_conta(self):
        f = rf.fontes()["andy2"]
        q = sl.para_bekker(f["solo"], f["largura"])
        r = rf.Banco(1).motor._rodar(rf.argumentos(f["raio"], f["largura"], 66.2, 0.2, q))["saida"]
        z, dp, _ = sl.equilibrio(66.2, 0.2, f["raio"], f["largura"], q)
        self.assertAlmostEqual(r["tracao_N"], dp[0], delta=0.4)
        self.assertAlmostEqual(r["afunda_m"], z[0], delta=1e-4)

    def test_cache_retoma_sem_rodar_de_novo(self):
        with tempfile.TemporaryDirectory() as d:
            exe = os.path.join(rf.RAIZ, "build/tools/rover_probe")
            args = rf.argumentos(0.1, 0.1, 20, 0.2, rf.LRV, aro=0.1, celula=0.01)
            a = rf.Motor([exe], d, "v1")
            r1 = a.simular(args)
            b = rf.Motor([exe], d, "v1")
            self.assertEqual(b.simular(args), r1)
            self.assertEqual((a.feitas, b.feitas, b.do_cache), (1, 0, 1))
            c = rf.Motor([exe], d, "v2")  # fonte C++ diferente: não reaproveita
            c.simular(args)
            self.assertEqual(c.feitas, 1)


class Dados(unittest.TestCase):
    def test_raio_cresce_nas_tres_versoes(self):
        """A frase da página: em todos os casos, tração/carga cresce com o raio."""
        with open(rf.PAGINA, encoding="utf-8") as f:
            R = json.load(f)["raio_resumo"]
        for var, r in R.items():
            self.assertEqual(r["crescem_com_o_raio"], r["casos"], var)
            self.assertEqual(r["maior_alavanca"], ["raio"] * 3, var)

    def test_comparacao_cobre_todos_os_pontos(self):
        with open(os.path.join(rf.DADOS, "comparacao.csv"), encoding="utf-8") as f:
            L = [l for l in csv.DictReader(f) if l["variante"] == "principal"]
        sem_carga = sum(e["carga_N"] is None for e in rf.ensaios())
        self.assertEqual(len(L), len(rf.ensaios()) + sem_carga)  # esses rodam nas duas cargas

    def test_pagina_usa_os_mesmos_numeros_do_csv(self):
        with open(rf.PAGINA, encoding="utf-8") as f:
            R = {(l["fonte"], l["variante"], l["grandeza"]): l["erro_pct_mediano"] for l in json.load(f)["erros"]}
        with open(os.path.join(rf.DADOS, "resumo_erros.csv"), encoding="utf-8") as f:
            for l in csv.DictReader(f):
                self.assertAlmostEqual(R[l["fonte"], l["variante"], l["grandeza"]], float(l["erro_pct_mediano"]), places=2)


if __name__ == "__main__":
    unittest.main()
