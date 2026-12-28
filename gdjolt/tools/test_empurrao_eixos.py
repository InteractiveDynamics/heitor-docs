#!/usr/bin/env python3
"""Testes de empurrao_eixos.py: python3 tools/test_empurrao_eixos.py"""
import csv
import math
import os
import tempfile
import unittest

import degrau_quasiestatico as publicada
import empurrao_eixos as ee


class ContaGeral(unittest.TestCase):
    def test_neutra_reproduz_a_publicada(self):
        for r, L, e in ee.CARROS.values():
            for mu in (0.4, 0.6, 0.8, 1.0):
                f, t = publicada.degrau_max(r, L, mu, e)
                self.assertAlmostEqual(ee.altura("diant", r, L, mu, e), f, places=6)
                self.assertAlmostEqual(ee.altura("tras", r, L, mu, e), t, places=6)

    def test_equilibrio_fecha_forca_e_momento(self):
        r, L, e = ee.CARROS["buggy"]
        h, mu, rho = 0.25, 0.8, 0.05
        q = ee.equilibrio(h, "tras", r, L, mu, e, rho=rho)
        ny, nz = q["ny"], -math.sqrt(1 - q["ny"] ** 2)
        fz, fy = q["n1"] * (nz + mu * ny), q["n1"] * (ny - mu * nz)
        self.assertAlmostEqual(fz + q["t2"], 0)
        self.assertAlmostEqual(fy + q["n2"], 1)
        p = ee.pose_rigida(h, "tras", L, r, e)
        # Em torno da origem no piso, embaixo da roda que sobe.
        cz, cy = -r * nz, r - r * ny
        momento = cz * fy - cy * fz + p["outro"][0] * q["n2"] - h * q["t2"] - p["cm"][0]
        self.assertAlmostEqual(momento, 0)

    def test_roda_sozinha_volta_a_deducao(self):
        for mu in (0.4, 1.0):
            self.assertAlmostEqual(ee.altura_da_roda(0, 1, mu, 0.3), 0.3 * (1 - 1 / math.sqrt(1 + mu * mu)))
        self.assertAlmostEqual(ee.altura_da_roda(1, 1, 1.0, 0.3), 0.3)

    def test_cada_termo_empurra_para_o_lado_certo(self):
        r, L, e = ee.CARROS["carro"]
        base = ee.altura("tras", r, L, 0.8, e)
        self.assertGreater(ee.altura("tras", r, L, 0.8, e, rho=0.05), base)
        self.assertLess(ee.altura("tras", r, L, 0.8, e, mu_outro=0.6), base)
        self.assertLess(ee.altura("tras", r, L, 0.8, e, acel=(0.05, 0.0)), base)
        self.assertGreater(ee.altura("tras", r, L, 0.8, e, d_sobe_y=0.01), base)
        self.assertGreater(ee.altura("tras", r, L, 0.8, e, d_angulo=0.02), base)


class Limite(unittest.TestCase):
    def test_bissecao_acha_o_milimetro(self):
        self.assertEqual(ee.achar_limite(lambda h: h <= 317), (317, []))

    def test_denuncia_vizinho_fora_de_ordem(self):
        self.assertEqual(ee.achar_limite(lambda h: h <= 317 or h == 322), (317, [322]))

    def test_recusa_limite_fora_da_faixa(self):
        with self.assertRaises(RuntimeError):
            ee.achar_limite(lambda h: True)


class Retomada(unittest.TestCase):
    def test_nao_refaz_nem_duplica(self):
        lista = [ee.caso("carro"), ee.caso("buggy"), ee.caso("carro", 0.6)]
        campos = ee.CAMPOS_CASO + ["x"]
        feitos = []

        def trabalho(c):
            feitos.append(ee.chave(c))
            return [dict(c, x=1)]

        with tempfile.TemporaryDirectory() as pasta:
            ee.completar("t.csv", campos, lista[:1], trabalho, saida=pasta)
            caminho = os.path.join(pasta, "t.csv")
            for _ in range(2):
                with open(caminho, newline="") as f:
                    pend = ee.faltam(lista, list(csv.DictReader(f)))
                ee.completar("t.csv", campos, pend, trabalho, saida=pasta)
            with open(caminho, newline="") as f:
                linhas = list(csv.DictReader(f))
        self.assertEqual(len(linhas), 3)
        self.assertEqual(len(feitos), 3)

    def test_casos_sem_repeticao(self):
        chaves = [ee.chave(c) for c in ee.casos()]
        self.assertEqual(len(chaves), len(set(chaves)))


class Janelas(unittest.TestCase):
    def serie(self):
        """100 instantes de 0,01 s: plano, quina com piso, quina sem piso em t = 0,5, topo."""
        eixos = {"diant": [], "tras": []}
        for i in range(1, 101):
            t = i / 100
            l = {k: 0.0 for k in ee.COLUNAS_BRUTAS}
            l.update(t=t, roda_y=0.3, piso_n=7000.0, quina_ny=0.0, junta_z=t)
            if t >= 0.3:
                l.update(quina_n=3000.0, quina_ny=0.2)
            if t >= 0.5:
                l.update(piso_n=0.0)
            eixos["tras"].append(l)
            eixos["diant"].append(dict(l, quina_n=0.0))
        return eixos

    def test_subindo_comeca_quando_larga_o_piso(self):
        e = self.serie()
        i0, i1 = ee.janela_subindo(e, "tras", 0.1)
        self.assertAlmostEqual(e["tras"][i0]["t"], 0.5)
        self.assertEqual(i1 - i0, 10)
        self.assertIsNone(ee.janela_subindo(e, "diant", 0.1))

    def test_travado_pega_o_fim(self):
        e = self.serie()
        i0, i1 = ee.janela_travado(e, 0.2)
        self.assertEqual((i1 - i0, i1), (20, 100))
        self.assertAlmostEqual(ee.resumir(e, "tras", (i0, i1))["sobe_junta_z"], 0.905)

    def test_travado_que_escapou_termina_antes_da_fuga(self):
        e = self.serie()
        for l in e["tras"]:
            l["roda_y"] = 0.30 if l["t"] < 0.9 else 0.45
            l["piso_n"] = 500.0 if l["t"] < 0.9 else 0.0
        self.assertTrue(ee.escapou(e))
        i0, i1 = ee.janela_travado(e, 0.1)
        self.assertAlmostEqual(e["tras"][i1 - 1]["t"], 0.69)
        self.assertEqual(i1 - i0, 10)
        i0, _ = ee.janela_travado(e, 1.0)       # não começa antes de tocar a quina
        self.assertAlmostEqual(e["tras"][i0]["t"], 0.3)


if __name__ == "__main__":
    unittest.main()
