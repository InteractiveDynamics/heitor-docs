#!/usr/bin/env python3
"""Testes de quina_viva.py: python3 tools/test_quina_viva.py"""
import os
import tempfile
import unittest

import quina_viva as qv

VARREDURA = """=== varredura de degrau · 720 passos ===
degrau  |        lumped         |        rocker         |        bogie          |        carro          |        buggy
--------+-----------------------+-----------------------+-----------------------+-----------------------+----------
0.29 m  |          —            | NAO    —       1.47°  |          —            | sim   5.8 s    8.14°  | sim   5.4 s   11.35° 
"""
TESTADORES = """degrau | montagem          | subiu | travessia | incl.máx | penetração | pulo
0.10 m | lumped · raio    | sim   |     5.1 s |    2.32° |   0.100 m  | 6.06 m/s
0.50 m | bogie             | NAO   |         — |    0.02° |   0.000 m  | 0.20 m/s
"""
RESUMO = """plataforma | incl.max | incl.@degrau | z final | alt.final | subiu | us/quadro (min/med/max) | slip méd
lumped     |    1.69° |        0.14° |    9.05 |     0.844 | NAO   |   76.5   86.0   212.7 |  -1.00
carro      |    8.14° |        6.34° |   15.85 |     0.859 | sim   |  106.7  134.6  3441.3 |   0.05
"""


class Leitura(unittest.TestCase):
    def test_varredura_pula_montagem_ausente(self):
        l = qv.ler_varredura(VARREDURA)
        self.assertEqual([x["montagem"] for x in l], ["rocker", "carro", "buggy"])
        self.assertEqual((l[0]["subiu"], l[0]["travessia_s"], l[0]["inclinacao_graus"]), (0, "", "1.47"))
        self.assertEqual((l[1]["subiu"], l[1]["travessia_s"], l[1]["altura_m"]), (1, "5.8", "0.29"))

    def test_testadores(self):
        a, b = qv.ler_testadores(TESTADORES)
        self.assertEqual((a["montagem"], a["penetracao_m"], a["pulo_m_s"]), ("lumped · raio", "0.100", "6.06"))
        self.assertEqual((b["subiu"], b["travessia_s"]), (0, ""))

    def test_resumo_sem_patinacao_fica_vazio(self):
        a, b = qv.ler_resumo(RESUMO, "0.3")
        self.assertEqual((a["patinacao"], b["patinacao"], b["altura_m"]), ("", "0.05", "0.30"))


class Limite(unittest.TestCase):
    def test_sem_furo(self):
        self.assertEqual(qv.limite({5: True, 6: True, 7: False}), (6, []))

    def test_furo_corta_e_a_subida_isolada_aparece(self):
        self.assertEqual(qv.limite({7: True, 5: True, 6: False, 8: False}), (5, [7]))

    def test_nada_sobe(self):
        self.assertEqual(qv.limite({5: False, 6: False}), (None, []))

    def test_salto_olha_os_dois_pares(self):
        self.assertEqual(qv.salto([27, 26, 28]), 2)
        self.assertEqual(qv.salto([27, 27, None]), 0)
        self.assertEqual(qv.salto([None, None, None]), "")

    def test_mu_da_conta_e_a_inversa_da_conta(self):
        r, L, e = qv.CARROS["buggy"]
        self.assertAlmostEqual(qv.mu_da_conta(min(qv.degrau_max(r, L, 0.8, e)), r, L, e), 0.8, places=6)

    def test_texto_marca_o_teto_da_busca(self):
        self.assertEqual(qv._texto((50, [], 50)), "50+")
        self.assertEqual(qv._texto((27, [29], 50)), "27 (e 29)")


class Campanha(unittest.TestCase):
    def test_comandos_nao_se_repetem_e_so_a_quina_muda(self):
        casos = qv.campanha()
        comandos = [c["comando"] for c in casos]
        self.assertEqual(len(comandos), len(set(comandos)))
        for c in casos:
            self.assertEqual(c["quina_mm"] == 0, "--edge-radius=0" in c["comando"])
        controles = {c["comando"] + " --edge-radius=0" for c in casos if c["quina_mm"] == 50}
        self.assertLessEqual(controles, set(comandos))

    def test_retoma_e_refaz_o_grupo_cortado(self):
        casos = [dict(comando=f"banco {i}", linhas=2) for i in range(3)]
        rodados = []

        def falso(c):
            rodados.append(c["comando"])
            return [dict(comando=c["comando"], montagem=m) for m in ("carro", "buggy")]

        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, "m.csv")
            self.assertEqual(qv.completar(casos[:2], caminho, falso), 2)
            with open(caminho) as f:
                inteiro = f.read()
            with open(caminho, "w") as f:            # corte no meio da última linha
                f.write(inteiro[:-9])
            rodados.clear()
            self.assertEqual(qv.completar(casos, caminho, falso), 2)
            self.assertEqual(sorted(rodados), ["banco 1", "banco 2"])
            self.assertEqual(len(qv.ler(caminho)), 6)
            self.assertEqual(qv.completar(casos, caminho, falso), 0)


if __name__ == "__main__":
    unittest.main()
