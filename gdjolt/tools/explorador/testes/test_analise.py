import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import amostragem as am
import analise as an


def bom(**k):
    l = {"id": "x", "falha": "", **am.PRAGYAN}
    for c in an.CORPOS:
        l.update({f"quebrou_plano_{c}": 0, f"carga_erro_{c}": 0.001, f"afunda_{c}": 0.007, f"rampa_{c}": 17})
    return {**l, **k}


class Pareto(unittest.TestCase):
    def test_caso_conhecido(self):
        ls = [dict(id=i, g=g, massa=m, torque=t) for i, g, m, t in (
            ("a", 20, 30, 5), ("b", 20, 30, 6), ("c", 10, 10, 1), ("d", 9, 11, 1), ("e", 15, 20, 9))]
        self.assertEqual([l["id"] for l in an.frente(ls, "g")], ["c", "e", "a"])

    def test_quem_nao_anda_fica_fora(self):
        ls = [dict(id=i, rampa_lua=g, massa=m, torque=1) for i, g, m in (("a", -1, 5), ("b", 0, 10), ("c", 9, 20))]
        self.assertEqual([l["id"] for l in an.frente(ls, "rampa_lua")], ["b", "c"])

    def test_iguais_ficam_os_dois(self):
        ls = [dict(id=i, g=1, massa=1, torque=1) for i in "ab"]
        self.assertEqual(len(an.frente(ls, "g")), 2)

    def test_melhores_que(self):
        ref = bom(id="ref", degrau_lua=9, degrau_terra=9)
        ls = [ref, dict(ref, id="leve", massa=20.0), dict(ref, id="pesado", massa=30.0),
              dict(ref, id="forte", torque=12.0), dict(ref, id="degrau pior", degrau_terra=8)]
        self.assertEqual([l["id"] for l in an.melhores_que(ls, ref)], ["leve"])


class Prcc(unittest.TestCase):
    def test_postos_com_empate(self):
        self.assertEqual(an.postos([10, 30, 10, 20]), [1.5, 4, 1.5, 3])

    def test_monotonico_nao_linear(self):
        rng = random.Random(5)
        a, b, c = ([rng.random() for _ in range(300)] for _ in range(3))
        r = an.prcc([a, b, c], [x ** 3 - 0.5 * y for x, y in zip(a, b)])
        self.assertGreater(r[0], 0.85)
        self.assertLess(r[1], -0.85)
        self.assertLess(abs(r[2]), 0.15)

    def test_igual_a_conta_pelos_residuos(self):
        """A outra definição: correlação entre o que sobra de x e de y depois de
        tirar de cada um a regressão linear (em postos) nos demais."""
        rng = random.Random(8)
        n = 120
        cols = [[rng.random() for _ in range(n)] for _ in range(3)]
        cols[1] = [0.6 * u + 0.4 * v for u, v in zip(cols[0], cols[1])]
        y = [u ** 5 - 0.5 * v + 0.2 * rng.random() for u, v in zip(cols[0], cols[1])]
        ps, py = [an.postos(c) for c in cols], an.postos(y)

        def residuo(alvo, outros):
            X = [[1.0] * n] + outros
            inv = an.inversa([[sum(a * b for a, b in zip(u, w)) for w in X] for u in X])
            xy = [sum(a * b for a, b in zip(u, alvo)) for u in X]
            beta = [sum(i * v for i, v in zip(l, xy)) for l in inv]
            return [t - sum(b * u[k] for b, u in zip(beta, X)) for k, t in enumerate(alvo)]

        for i, v in enumerate(an.prcc(cols, y)):
            outros = [p for j, p in enumerate(ps) if j != i]
            a, b = residuo(ps[i], outros), residuo(py, outros)
            r = sum(p * q for p, q in zip(a, b)) / (sum(p * p for p in a) * sum(q * q for q in b)) ** 0.5
            self.assertAlmostEqual(v, r, places=6)

    def test_desconta_parametro_que_so_anda_junto(self):
        """b acompanha a, mas y só depende de a: a correlação simples engana."""
        rng = random.Random(6)
        a = [rng.random() for _ in range(400)]
        b = [x + 0.3 * rng.random() for x in a]
        r = an.prcc([a, b], [x + 0.05 * rng.random() for x in a])
        self.assertGreater(r[0], 0.9)
        self.assertLess(abs(r[1]), 0.15)

    def test_intervalo_contem_o_valor_e_repete(self):
        rng = random.Random(7)
        ls = [{"a": rng.random(), "b": rng.random()} for _ in range(80)]
        for l in ls:
            l["y"] = l["a"] + rng.random()
        r = an.prcc_com_intervalo(ls, "y", ["a", "b"], voltas=100)
        self.assertEqual(r, an.prcc_com_intervalo(ls, "y", ["a", "b"], voltas=100))
        for v, lo, hi in r.values():
            self.assertTrue(lo <= v <= hi)


class Validade(unittest.TestCase):
    def test_motivos(self):
        self.assertIsNone(an.motivo_descarte(bom()))
        for k, trecho in (({"falha": "tempo"}, "falhou"), ({"quebrou_plano_lua": 1}, "tombou"),
                          ({"carga_erro_terra": -0.03}, "2 %"), ({"afunda_terra": 0.05}, "meio raio"),
                          ({"afunda_lua": 0.0005}, "3 células")):
            self.assertIn(trecho, an.motivo_descarte(bom(**k)))

    def test_csv_volta_a_numero(self):
        l = an.numerico([{"id": "007", "falha": "", "massa": "26", "x": ""}])[0]
        self.assertEqual(l, {"id": "007", "falha": "", "massa": 26.0, "x": ""})


if __name__ == "__main__":
    unittest.main()
