"""De gdjolt/: python3 -m unittest discover -s tools/garras/testes"""
import json
import math
import os
import subprocess
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
import refazer as rf

BANCO = rf.ontem.BANCO


class Motorredutor(unittest.TestCase):
    def test_ajuste_passa_perto_das_fichas(self):
        for t, m in ((2, 0.094), (6, 0.194), (15, 0.46), (30, 0.77)):
            self.assertLess(abs(rf.motor_piso(t) / m - 1), 0.12)

    def test_teto_acima_do_piso_e_crescentes(self):
        ts = [0.1, 1, 2.627, 10, 20]
        for f in (rf.motor_piso, rf.motor_teto):
            self.assertEqual([f(t) for t in ts], sorted(f(t) for t in ts))
        self.assertTrue(all(rf.motor_teto(t) > rf.motor_piso(t) for t in ts))


class Escolha(unittest.TestCase):
    def setUp(self):
        self.todos = rf.carregar_ontem()
        self.l = rf.escolher(self.todos)

    def test_60_sem_repetir_com_os_obrigatorios(self):
        ids = [l["id"] for l in self.l]
        self.assertEqual((len(ids), len(set(ids)), ids[:2]), (60, 60, ["pragyan", "p044"]))
        self.assertTrue(set(rf.OBRIGATORIOS) <= set(ids))

    def test_so_projetos_validos_ontem(self):
        bons = {l["id"] for l in rf.analise.validos(self.todos)[0]}
        self.assertTrue(all(l["id"] in bons for l in self.l))

    def test_os_40_primeiros_cobrem_a_faixa(self):
        r = [l["rampa_lua"] for l in self.l]
        self.assertLessEqual(min(r[:40]), min(r) + 1)
        self.assertGreaterEqual(max(r[:40]), max(r) - 1)


class Opcoes(unittest.TestCase):
    def test_garra_do_pragyan_e_8_mm(self):
        self.assertEqual(rf.garra({"raio": 0.085}, "arco")[0], "--garra-altura=0.00799")

    def test_projeto_acrescenta_as_opcoes(self):
        class Falso:
            def simular(self, args):
                self.args = args
                return {}
        m = Falso()
        rf.Projeto(m, rf.am.PRAGYAN, ["--garra-altura=0.008"]).rampa("lua", 7)
        self.assertIn("--garra-altura=0.008", m.args)
        self.assertIn("--faixa=7,7,1", m.args)
        self.assertIn("--iteracoes=160", m.args)


@unittest.skipUnless(os.path.exists(BANCO), "banco não compilado")
class Banco(unittest.TestCase):
    def rodar(self, *a):
        return subprocess.run([BANCO, *a], capture_output=True, text=True, timeout=60)

    def roda(self, *a, s=0.2):
        p = self.rodar("roda", "--carga=7", f"--patinacao={s}", "--cell=0.005", "--speed=0.1", *a)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_recusa_garra_impossivel(self):
        for a in ("--garra-altura=-0.001", "--garra-altura=0.085", "--garra-numero=-1", "--garra-numero=2.5",
                  "--garra-modelo=outro", "--massa-motor=-1"):
            self.assertEqual(self.rodar("parado", a).returncode, 1, a)

    def test_roda_pede_carga_e_patinacao(self):
        self.assertEqual(self.rodar("roda", "--patinacao=0.2").returncode, 1)
        self.assertEqual(self.rodar("roda", "--carga=7", "--patinacao=1").returncode, 1)

    def test_sem_altura_ou_sem_numero_e_lisa(self):
        lisa = self.roda()
        self.assertEqual(lisa, self.roda("--garra-altura=0", "--garra-numero=12"))
        self.assertEqual(lisa, self.roda("--garra-altura=0.008", "--garra-numero=0"))

    def test_arco_multiplica_o_torque(self):
        """O torque da roda vem só do cisalhamento: sobe o fator da fórmula."""
        lisa, g = self.roda(), self.roda("--garra-altura=0.008", "--garra-modelo=arco")
        self.assertAlmostEqual(g["torque_Nm"] / lisa["torque_Nm"], 1 + 12 * 0.008 / (2 * math.pi * 0.085), delta=0.01)

    def test_ganho_para_no_numero_minimo_e_no_teto(self):
        for m, a, b in (("bekker", 40, 80), ("arco", 45, 90)):
            x, y = (self.roda("--garra-altura=0.012", f"--garra-numero={n}", f"--garra-modelo={m}") for n in (a, b))
            self.assertEqual(x["tracao_N"], y["tracao_N"], m)

    def test_motor_soma_no_cubo(self):
        r = json.loads(self.rodar("parado", "--json", "--iteracoes=160", "--massa-motor=0.5").stdout)
        self.assertAlmostEqual(r["massa"], 29.0, places=3)
        self.assertAlmostEqual(r["massa_roda"], 1.25, places=3)
        self.assertAlmostEqual(r["carga_parado_N"] / (29 * 1.62), 1, delta=0.02)
        self.assertFalse(r["quebrou"])


if __name__ == "__main__":
    unittest.main()
