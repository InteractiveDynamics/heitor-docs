import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import amostragem as am


class Amostragem(unittest.TestCase):
    def test_mesma_semente_mesma_amostra(self):
        self.assertEqual(am.hipercubo(40, 7), am.hipercubo(40, 7))
        self.assertNotEqual(am.hipercubo(40, 7), am.hipercubo(40, 8))
        self.assertEqual(am.sortear(30, 1), am.sortear(30, 1))

    def test_um_ponto_por_fatia(self):
        n = 50
        pontos = am.hipercubo(n, 3)
        for nome, (a, b, escala) in am.FAIXAS.items():
            if escala == "log":
                us = [math.log(p[nome] / a) / math.log(b / a) for p in pontos]
            else:
                us = [(p[nome] - a) / (b - a) for p in pontos]
            self.assertEqual(sorted(int(u * n) for u in us), list(range(n)), nome)

    def test_recusas(self):
        self.assertIsNone(am.recusa(am.PRAGYAN))
        self.assertIn("40 %", am.recusa(dict(am.PRAGYAN, massa=10)))
        self.assertIn("2 cm", am.recusa(dict(am.PRAGYAN, raio=0.12, massa=50, entre_eixos=0.45)))

    def test_sortear_junta_a_meta_e_conta_recusas(self):
        aceitos, motivos, n = am.sortear(60, 2)
        self.assertGreaterEqual(len(aceitos), 60)
        self.assertEqual(len(aceitos) + sum(motivos.values()), n)
        self.assertTrue(all(am.recusa(p) is None for p in aceitos))


if __name__ == "__main__":
    unittest.main()
