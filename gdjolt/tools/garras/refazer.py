#!/usr/bin/env python3
"""Refaz 60 projetos do explorador com garra e com motor que pesa. De gdjolt/:

    python3 tools/garras/refazer.py --fase garra --limite-min 20    # um lote; retoma
    python3 tools/garras/refazer.py --fase garra --corpo terra
    python3 tools/garras/refazer.py --fase alturas

Fases: ver FASES, `alturas` e `vizinhos`. O cache fica em build/garras/cache/ (ignorado pelo
git); as tabelas, em tools/garras/dados/, são regravadas a cada projeto. Os
arquivos do explorador só são lidos. Sai com 3 se o lote acabou antes do fim.
"""
import argparse
import csv
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # gdjolt/
sys.path.insert(0, os.path.join(RAIZ, "tools/explorador"))
import amostragem as am
import analise
import motor as mt
import varrer as ontem

DADOS = os.path.join(AQUI, "dados")
OBRIGATORIOS = ("pragyan", "p044", "p034", "p092")
GARRA_POR_RAIO, NUMERO = 0.094, 12  # 8 mm e 12 garras no Pragyan
ALTURAS_MM = (0, 4, 8, 12, 16)


# ---- motor ------------------------------------------------------------------

def ajuste_redutores():
    """(a, b) de m = a·T^b, por mínimos quadrados em log, das fichas."""
    with open(os.path.join(DADOS, "redutores.csv"), encoding="utf-8") as f:
        p = [(math.log(float(l["torque_continuo_Nm"])), math.log(float(l["massa_kg"]))) for l in csv.DictReader(f)]
    mx, my = sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)
    b = sum((x - mx) * (y - my) for x, y in p) / sum((x - mx) ** 2 for x, _ in p)
    return math.exp(my - b * mx), b


def motor_piso(torque):
    """Só o redutor, das fichas maxon: menos que isto o motorredutor não pesa."""
    a, b = ajuste_redutores()
    return a * torque ** b


def motor_teto(torque):
    """Motor e redutor, regra do RoverDevKit (parametric_mers.py)."""
    return 0.15 + 0.10 * torque


# ---- fases ------------------------------------------------------------------

def garra(p, modelo, altura=None, numero=NUMERO):
    h = GARRA_POR_RAIO * p["raio"] if altura is None else altura
    return [f"--garra-altura={h:.5f}", f"--garra-numero={numero}", f"--garra-modelo={modelo}"]


def peso(p, regra):
    return [f"--massa-motor={regra(p['torque']):.4f}"]


# `arco` é a fórmula escolhida por conferir.py contra Ding; `bekker`, o controle.
FASES = {
    "liso": lambda p: [],
    "garra": lambda p: garra(p, "arco"),
    "bekker": lambda p: garra(p, "bekker"),
    "garra8": lambda p: garra(p, "arco", 0.008),
    "garra_piso": lambda p: garra(p, "arco") + peso(p, motor_piso),
    "garra_teto": lambda p: garra(p, "arco") + peso(p, motor_teto),
    "piso": lambda p: peso(p, motor_piso),
    "teto": lambda p: peso(p, motor_teto),
}


class Projeto(ontem.Projeto):
    """O projeto de ontem, com opções a mais em toda simulação."""

    def __init__(self, motor, p, opcoes):
        # Os dados salvos daqui são da quina padrão do Jolt, de 50 mm.
        super().__init__(motor, p, {"quina": 0.05})
        self.opcoes = list(opcoes)

    def caso(self, modo, corpo, *extra):
        return super().caso(modo, corpo, *extra, *self.opcoes)

    def medir_em(self, corpo, chute_rampa, chute_degrau):
        plano = self.caso("parado", corpo)
        r = self.rampa_max(corpo, chute_rampa)
        lim = self.rampa(corpo, r) if r >= 0 else None
        acima = self.rampa(corpo, r + 1) if r < ontem.RAMPA_MAX else None
        d = self.degrau_max(corpo, chute_degrau)
        return {
            "massa_total": plano["massa"], "rampa": r, "degrau": d,
            "carga_erro": plano["carga_parado_N"] / (plano["massa"] * plano["gravidade"]) - 1,
            "afunda": plano["afunda_parado_m"], "patina_plano": plano["patinacao"], "quebrou_plano": int(plano["quebrou"]),
            "patina_limite": lim["patinacao"] if lim else "", "torque_limite": lim["torque_medio"] if lim else "",
            "torque_acima": acima["torque_medio"] if acima else "", "quebrou_acima": int(acima["quebrou"]) if acima else "",
        }


# ---- escolha ----------------------------------------------------------------

def carregar_ontem():
    with open(os.path.join(RAIZ, "tools/explorador/dados/projetos.csv"), encoding="utf-8") as f:
        return analise.numerico(list(csv.DictReader(f)))


def espalhar(xs):
    """Reordena para que qualquer começo da lista cubra a faixa toda."""
    bits = max(1, (len(xs) - 1).bit_length())
    chave = lambda i: int(f"{i:0{bits}b}"[::-1], 2)
    return [xs[i] for i in sorted(range(len(xs)), key=chave)]


def escolher(linhas, n=60):
    """Obrigatórios, frente da Lua e o resto espalhado, dos piores aos melhores."""
    bons, _ = analise.validos(linhas)
    por_id = {l["id"]: l for l in bons}
    ids = list(OBRIGATORIOS)
    ids += [l["id"] for l in analise.frente(bons, "rampa_lua") if l["id"] not in ids]
    resto = [l for l in bons if l["id"] not in ids]
    ids += [l["id"] for l in analise.espalhados(resto, n - len(ids))]
    demais = sorted((por_id[i] for i in ids[2:]), key=lambda l: (l["rampa_lua"], l["id"]))
    return [por_id["pragyan"], por_id["p044"]] + espalhar(demais)


def validade(l, raio):
    """Os mesmos cortes de ontem, para um corpo só. Texto vazio é válido."""
    if l["quebrou_plano"]:
        return "tombou ou explodiu no plano"
    if abs(l["carga_erro"]) > 0.02:
        return "carga fora de m·g em mais de 2 %"
    if l["afunda"] > 0.5 * raio:
        return "afunda mais de meio raio"
    if math.sqrt(2 * raio * max(l["afunda"], 0)) < 3 * analise.CELULA:
        return "contato com menos de 3 células"
    return ""


# ---- execução ---------------------------------------------------------------

def gravar(nome, linhas):
    campos = list(dict.fromkeys(k for l in linhas for k in l))
    tmp = os.path.join(DADOS, nome + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, campos, restval="", lineterminator="\n")
        w.writeheader()
        w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in l.items()} for l in linhas)
    os.replace(tmp, os.path.join(DADOS, nome))


def rodar(nome, tarefas, procs):
    """tarefas: [(linha base, função)]. Regrava a tabela a cada uma que acaba.
    Devolve True se nenhuma ficou para o próximo lote."""
    feitas, t0 = {}, time.monotonic()
    with ThreadPoolExecutor(procs) as ex:
        fut = {ex.submit(f): i for i, (_, f) in enumerate(tarefas)}
        for f in as_completed(fut):
            base = tarefas[fut[f]][0]
            try:
                feitas[fut[f]] = {**base, "falha": "", **f.result()}
            except ontem.Falhou as e:
                feitas[fut[f]] = {**base, "falha": str(e)}
            except mt.LoteEsgotado:
                continue
            gravar(nome, [feitas[i] for i in sorted(feitas)])
            print(f"  {nome} {len(feitas)}/{len(tarefas)} · {time.monotonic() - t0:.0f} s · {base['id']} "
                  + " ".join(f"{k}={feitas[fut[f]].get(k)}" for k in ("rampa", "degrau", "invalido", "falha")), flush=True)
    return len(feitas) == len(tarefas)


def fase_projetos(motor, fase, corpo, lista, procs):
    def uma(l):
        p = {k: l[k] for k in am.FAIXAS}
        m = Projeto(motor, p, FASES[fase](p)).medir_em(corpo, int(l[f"rampa_{corpo}"]) + ("garra" in fase or fase == "bekker"),
                                                       int(l[f"degrau_{corpo}"]))
        return {**m, "invalido": validade(m, p["raio"])}

    return rodar(f"{fase}_{corpo}.csv", [({"id": l["id"]}, lambda l=l: uma(l)) for l in lista], procs)


def fase_alturas(motor, lista, procs):
    tarefas = []
    for l in lista[:2]:
        p = {k: l[k] for k in am.FAIXAS}
        for corpo in ontem.CORPOS:
            for modelo in ("arco", "bekker"):
                for mm in ALTURAS_MM:
                    P = Projeto(motor, p, garra(p, modelo, mm / 1000) if mm else [])
                    tarefas.append(({"id": l["id"], "corpo": corpo, "modelo": modelo, "altura_mm": mm},
                                    lambda P=P, c=corpo, l=l: {"rampa": P.rampa_max(c, int(l[f"rampa_{c}"]))}))
    return rodar("alturas.csv", tarefas, procs)


def fase_vizinhos(motor, lista, procs):
    """A bisseção supõe que quem sobe x sobe menos que x. Aqui se simula cada
    grau a até 3 do limite achado, liso e com garra, para ver quanto isso erra."""
    tarefas = []
    for fase in ("liso", "garra"):
        achado = {l["id"]: int(float(l["rampa"])) for l in csv.DictReader(open(os.path.join(DADOS, "garra_lua.csv"), encoding="utf-8"))}
        for l in lista:
            lim = achado[l["id"]] if fase == "garra" else int(l["rampa_lua"])
            if lim < 0:
                continue
            p = {k: l[k] for k in am.FAIXAS}
            P = Projeto(motor, p, FASES[fase](p))
            graus = range(max(0, lim - 3), min(ontem.RAMPA_MAX, lim + 3) + 1)

            def uma(P=P, graus=graus):
                sobe = [g for g in graus if P.rampa("lua", g)["sobe"]]
                falha = [g for g in graus if g not in sobe]
                return {"maior_que_sobe": max(sobe, default=-1), "menor_que_falha": min(falha, default="")}
            tarefas.append(({"id": l["id"], "fase": fase, "limite": lim}, uma))
    return rodar("vizinhos.csv", tarefas, procs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fase", required=True, choices=[*FASES, "alturas", "vizinhos"])
    ap.add_argument("--corpo", default="lua", choices=list(ontem.CORPOS))
    ap.add_argument("--quantos", type=int, default=60, help="só os primeiros da lista")
    ap.add_argument("--limite-min", type=float, default=20)
    ap.add_argument("--procs", type=int, default=4, help="cada processo usa ~12 MB")
    a = ap.parse_args()

    if not os.path.exists(ontem.BANCO) or os.path.getmtime(ontem.BANCO) < max(map(os.path.getmtime, ontem.FONTES)):
        sys.exit("banco velho: rode JOLT_ROOT=build/abi ./tools/build_probe.sh rover_probe")
    lista = escolher(carregar_ontem())
    gravar("projetos.csv", [{"id": l["id"], **{k: l[k] for k in am.FAIXAS}} for l in lista])
    motor = mt.Motor(["nice", "-n", "10", ontem.BANCO], os.path.join(RAIZ, "build/garras/cache"), mt.hash_arquivos(ontem.FONTES),
                     240, time.monotonic() + 60 * a.limite_min)
    if a.fase == "alturas":
        ok = fase_alturas(motor, lista, a.procs)
    elif a.fase == "vizinhos":
        ok = fase_vizinhos(motor, lista[:a.quantos], a.procs)
    else:
        ok = fase_projetos(motor, a.fase, a.corpo, lista[:a.quantos], a.procs)
    print(f"simulou {motor.feitas} casos ({motor.segundos:.0f} s de processo), {motor.do_cache} do cache, {motor.falhas} falhas")
    if not ok:
        print("INCOMPLETO: rode de novo para continuar")
        sys.exit(3)


if __name__ == "__main__":
    main()
