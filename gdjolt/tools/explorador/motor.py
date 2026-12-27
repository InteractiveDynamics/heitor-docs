"""Motor de experimentos: uma simulação por processo, com cache em disco.

Cada simulação vira um arquivo JSON com o nome do hash dos parâmetros e dos
fontes C++. Parar no meio perde só o que estava rodando. Falha (tempo, queda,
saída inválida) também fica gravada, para a retomada não insistir nela.
"""
import hashlib
import json
import math
import os
import subprocess
import tempfile
import threading
import time


class LoteEsgotado(Exception):
    """Acabou o tempo do lote; o que falta fica para a próxima chamada."""


def hash_arquivos(caminhos):
    h = hashlib.sha256()
    for c in sorted(map(str, caminhos)):
        with open(c, "rb") as f:
            h.update(os.path.basename(c).encode() + b"\0" + hashlib.sha256(f.read()).digest())
    return h.hexdigest()


class Motor:
    def __init__(self, comando, pasta, versao, tempo_limite=60.0, prazo=None, refazer_falhas=False):
        self.comando = [str(c) for c in comando]
        self.pasta = str(pasta)
        self.versao = versao
        self.tempo_limite = tempo_limite
        self.prazo = prazo  # instante de time.monotonic() a partir do qual nada novo começa
        self.refazer_falhas = refazer_falhas
        self.feitas = self.do_cache = self.falhas = 0
        self.segundos = 0.0
        self._trava = threading.Lock()
        os.makedirs(self.pasta, exist_ok=True)

    def chave(self, args):
        texto = json.dumps([self.versao, sorted(args)], ensure_ascii=False)
        return hashlib.sha256(texto.encode()).hexdigest()

    def caminho(self, args):
        k = self.chave(args)
        return os.path.join(self.pasta, k[:2], k + ".json")

    def _ler(self, caminho):
        try:
            with open(caminho, encoding="utf-8") as f:
                r = json.load(f)
            return r if isinstance(r, dict) and ("saida" in r or "erro" in r) else None
        except (OSError, ValueError):
            return None

    def _gravar(self, caminho, registro):
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(caminho), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(registro, f, ensure_ascii=False)
            os.replace(tmp, caminho)  # troca atômica: nunca há arquivo pela metade
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    def simular(self, args):
        """Roda (ou busca no cache) um caso. Devolve a saída do banco, ou
        {"erro": ..., "detalhe": ...} se a simulação falhou."""
        caminho = self.caminho(args)
        r = self._ler(caminho)
        if r is not None and not ("erro" in r and self.refazer_falhas):
            with self._trava:
                self.do_cache += 1
            return r["saida"] if "saida" in r else r
        if self.prazo is not None and time.monotonic() >= self.prazo:
            raise LoteEsgotado()
        inicio = time.monotonic()
        r = self._rodar(args)
        gasto = time.monotonic() - inicio
        r.update(args=list(args), segundos=round(gasto, 3))
        self._gravar(caminho, r)
        with self._trava:
            self.feitas += 1
            self.segundos += gasto
            if "erro" in r:
                self.falhas += 1
                with open(os.path.join(self.pasta, "falhas.jsonl"), "a", encoding="utf-8") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return r["saida"] if "saida" in r else r

    def _rodar(self, args):
        try:
            p = subprocess.run(self.comando + list(args), capture_output=True, timeout=self.tempo_limite)
        except subprocess.TimeoutExpired:
            return {"erro": "tempo", "detalhe": f"passou de {self.tempo_limite} s"}
        if p.returncode != 0:
            return {"erro": "queda", "detalhe": f"saída {p.returncode}: {p.stderr.decode(errors='replace')[-300:]}"}
        try:
            saida = json.loads(p.stdout)
            if not isinstance(saida, dict) or "sobe" not in saida or "quebrou" not in saida:
                raise ValueError("faltam campos")
            if any(isinstance(v, float) and not math.isfinite(v) for v in saida.values()):
                raise ValueError("número não finito")
        except ValueError as e:
            return {"erro": "saida", "detalhe": f"{e}: {p.stdout[:200]!r}"}
        return {"saida": saida}


def busca_limite(sobe, minimo, maximo, chute, passo=2):
    """Maior inteiro de [minimo, maximo] em que `sobe(x)` é verdade, supondo que
    quem sobe x sobe menos que x. Devolve minimo − 1 se nem o mínimo sobe.

    Parte do chute, abre a passos dobrados até cercar o limite e fecha por
    bisseção: um chute bom custa 2 ou 3 simulações em vez de 5 ou 6."""
    bom, ruim = minimo - 1, maximo + 1
    x = min(max(chute, minimo), maximo)
    while ruim - bom > 1:
        if sobe(x):
            bom = x
        else:
            ruim = x
        if bom < minimo:  # só falhas até aqui: desce
            x = max(ruim - passo, minimo)
            passo *= 2
        elif ruim > maximo:  # só acertos até aqui: sobe
            x = min(bom + passo, maximo)
            passo *= 2
        else:
            x = (bom + ruim) // 2
    return bom
