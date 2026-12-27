import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
import motor as mt

FALSO = [sys.executable, os.path.join(AQUI, "banco_falso.py")]


class ComPasta(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pasta = os.path.join(self._tmp.name, "cache")
        self.conta = os.path.join(self._tmp.name, "conta")

    def motor(self, **k):
        k.setdefault("versao", "v1")
        return mt.Motor(FALSO, self.pasta, **k)

    def execucoes(self):
        try:
            with open(self.conta, encoding="utf-8") as f:
                return len(f.readlines())
        except FileNotFoundError:
            return 0


class Cache(ComPasta):
    def test_nao_repete(self):
        args = ["--x=3", f"--conta={self.conta}"]
        a = self.motor().simular(args)
        m = self.motor()
        self.assertEqual(m.simular(list(reversed(args))), a)  # a ordem não importa
        self.assertEqual((self.execucoes(), m.feitas, m.do_cache), (1, 0, 1))

    def test_fonte_novo_invalida(self):
        args = ["--x=3", f"--conta={self.conta}"]
        self.motor().simular(args)
        self.motor(versao="v2").simular(args)
        self.assertEqual(self.execucoes(), 2)

    def test_hash_muda_com_o_conteudo(self):
        c = os.path.join(self._tmp.name, "a.h")
        hashes = []
        for texto in ("um", "dois"):
            with open(c, "w", encoding="utf-8") as f:
                f.write(texto)
            hashes.append(mt.hash_arquivos([c]))
        self.assertNotEqual(*hashes)

    def test_arquivo_truncado_e_refeito(self):
        args = ["--x=3", f"--conta={self.conta}"]
        m = self.motor()
        a = m.simular(args)
        with open(m.caminho(args), "w", encoding="utf-8") as f:
            f.write('{"saida": {"so')
        self.assertEqual(self.motor().simular(args), a)
        self.assertEqual(self.execucoes(), 2)


class Falhas(ComPasta):
    def test_cada_defeito_vira_falha_registrada(self):
        casos = {"queda": "queda", "lixo": "saida", "nan": "saida", "faltando": "saida"}
        m = self.motor()
        for modo, erro in casos.items():
            self.assertEqual(m.simular([f"--modo={modo}"])["erro"], erro, modo)
        self.assertEqual(m.falhas, len(casos))
        with open(os.path.join(self.pasta, "falhas.jsonl"), encoding="utf-8") as f:
            self.assertEqual([json.loads(l)["erro"] for l in f], list(casos.values()))

    def test_tempo_esgotado(self):
        t = time.monotonic()
        r = self.motor(tempo_limite=0.5).simular(["--modo=lento"])
        self.assertEqual(r["erro"], "tempo")
        self.assertLess(time.monotonic() - t, 5)

    def test_falha_so_repete_se_pedirem(self):
        args = ["--modo=queda", f"--conta={self.conta}"]
        self.motor().simular(args)
        self.motor().simular(args)
        self.assertEqual(self.execucoes(), 1)
        self.motor(refazer_falhas=True).simular(args)
        self.assertEqual(self.execucoes(), 2)


class Retomada(ComPasta):
    def test_prazo_vencido_usa_cache_mas_nao_comeca_nada(self):
        self.motor().simular(["--x=1"])
        m = self.motor(prazo=time.monotonic() - 1)
        self.assertTrue(m.simular(["--x=1"])["sobe"])
        with self.assertRaises(mt.LoteEsgotado):
            m.simular(["--x=2"])

    def test_continua_depois_de_kill(self):
        """Mata o processo inteiro no meio e confere que só o que faltava roda."""
        codigo = (
            "import sys; sys.path.insert(0, sys.argv[1]); import motor\n"
            "m = motor.Motor(sys.argv[4:], sys.argv[2], 'v1')\n"
            "for x in range(3): m.simular([f'--x={x}', '--conta=' + sys.argv[3]])\n"
            "print('pronto', flush=True)\n"
            "m.simular(['--modo=lento'])\n"
        )
        p = subprocess.Popen(
            [sys.executable, "-c", codigo, os.path.join(AQUI, ".."), self.pasta, self.conta, *FALSO],
            stdout=subprocess.PIPE, start_new_session=True)
        self.assertEqual(p.stdout.readline().strip(), b"pronto")
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        p.stdout.close()
        m = self.motor()
        for x in range(5):
            m.simular([f"--x={x}", f"--conta={self.conta}"])
        self.assertEqual((m.do_cache, m.feitas, self.execucoes()), (3, 2, 5))


class Busca(unittest.TestCase):
    def test_acha_o_limite_de_qualquer_chute(self):
        for limite in range(-1, 11):
            for chute in range(-3, 14):
                vistos = []

                def sobe(x):
                    vistos.append(x)
                    return x <= limite

                self.assertEqual(mt.busca_limite(sobe, 0, 10, chute), limite)
                self.assertEqual(len(vistos), len(set(vistos)), "simulou duas vezes o mesmo caso")
                self.assertTrue(all(0 <= x <= 10 for x in vistos))

    def test_chute_certo_e_barato(self):
        n = []
        mt.busca_limite(lambda x: n.append(x) or x <= 16, 0, 35, 16)
        self.assertLessEqual(len(n), 3)


if __name__ == "__main__":
    unittest.main()
