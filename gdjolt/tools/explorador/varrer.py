#!/usr/bin/env python3
"""Refaz a varredura de projetos do rover. De gdjolt/:

    python3 tools/explorador/varrer.py                  # tudo; retoma de onde parou
    python3 tools/explorador/varrer.py --limite-min 8   # um lote de até 8 min
    python3 tools/explorador/varrer.py --fase piloto    # 6 projetos, mede o tempo

Fases: piloto, varredura, monotonia, convergencia, solo. O cache fica em
build/explorador/ (ignorado pelo git) e as tabelas em tools/explorador/dados/.
"""
import argparse
import csv
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # gdjolt/
sys.path.insert(0, AQUI)
import amostragem as am
import analise
import motor as mt

BANCO = os.path.join(RAIZ, "build/tools/rover_probe")
FONTES = [os.path.join(RAIZ, f) for f in (
    "tools/rover_probe.cpp", "src/rover_rig.h", "src/rocker_rig.h", "src/lunar_soil.h", "src/jolt_layers.h")]
DADOS = os.path.join(AQUI, "dados")

META, SEMENTE = 240, 20261227
RAMPA_MAX = 35  # graus: o ângulo de atrito do solo
LUA, TERRA = 1.62, 9.81
CORPOS = {"lua": LUA, "terra": TERRA}
# Rampa e plano com 5 mm, porque rover leve toca menos de 3 células de 10 mm.
# Degrau com 10 mm: quem decide é o contato rígido com a quina.
# A quina é viva: o Jolt arredonda a caixa com 50 mm se ninguém pedir, e isso
# dava de 2 a 5 cm de degrau a mais.
NUM = {"celula": 0.005, "celula_degrau": 0.01, "subpassos": 8, "iteracoes": 160, "quina": 0}

SOLOS = {  # Carrier, LPI/USRA: os cinco solos do projeto do LRV, em SI
    "A": {"c": 0, "phi": 31, "K": 0.0102, "kc": 0},
    "A1": {"c": 0, "phi": 31, "K": 0.0254, "kc": 0},
    "B": {"c": 170, "phi": 35, "K": 0.0178, "kc": 1400},
    "C": {"c": 350, "phi": 39, "K": 0.0254, "kc": 2800},
    "C1": {"c": 350, "phi": 39, "K": 0.0102, "kc": 2800},
}
# Um parâmetro por vez, nos extremos que aparecem nos cinco solos.
SOLO_UM = {f"{k}={v:g}": dict(SOLOS["B"], **{k: v})
           for k, vs in (("c", (0, 350)), ("phi", (31, 39)), ("K", (0.0102, 0.0254)), ("kc", (0, 2800))) for v in vs}


class Falhou(Exception):
    pass


class Projeto:
    """Um projeto diante do banco: monta os argumentos e procura os limites."""

    def __init__(self, motor, p, num=None, solo=None):
        self.motor, self.p, self.num, self.solo = motor, p, dict(NUM, **(num or {})), solo

    def caso(self, modo, corpo, *extra):
        p, n = self.p, self.num
        args = [modo, "--json", f"--gravity={CORPOS[corpo]}", f"--substeps={n['subpassos']}", f"--iteracoes={n['iteracoes']}",
                f"--cell={n['celula_degrau'] if modo == 'degrau' else n['celula']}",
                f"--roda-raio={p['raio']}", f"--roda-largura={p['largura']}", f"--massa={p['massa']}",
                f"--entre-eixos={p['entre_eixos']}", f"--cm={p['raio'] + p['cm']:.5f}", f"--torque={p['torque']}", *extra]
        if self.solo:
            args += [f"--solo-{k}={v}" for k, v in self.solo.items()]
        r = self.motor.simular(args)
        if "erro" in r:
            raise Falhou(f"{modo} {corpo} {' '.join(extra)}: {r['erro']}")
        return r

    def rampa(self, corpo, g):
        return self.caso("rampa", corpo, f"--faixa={g},{g},1")

    def degrau(self, corpo, cm):
        return self.caso("degrau", corpo, f"--altura={cm / 100}", f"--edge-radius={self.num['quina']:g}")

    def teto_degrau(self):
        return int(200 * self.p["raio"] + 1e-6)  # até 2 raios, em cm

    def rampa_max(self, corpo, chute):
        return mt.busca_limite(lambda g: self.rampa(corpo, g)["sobe"], 0, RAMPA_MAX, chute)

    def degrau_max(self, corpo, chute):
        """0 quer dizer que nem 1 cm ele sobe."""
        return mt.busca_limite(lambda h: self.degrau(corpo, h)["sobe"], 1, self.teto_degrau(), chute)

    def chutes(self):
        """De onde a busca parte; só muda quantas simulações ela gasta. Ajustado
        a olho num ensaio de 79 projetos: com torque abaixo de ~0,2 do peso da
        roda vezes o raio ele não anda, e acima de ~0,6 quem limita é o solo."""
        c = {}
        for corpo, g in CORPOS.items():
            tau = self.p["torque"] / (self.p["massa"] * g / 6 * self.p["raio"])
            c[f"rampa_{corpo}"] = round(max(0, min(18 if corpo == "lua" else 14, 35 * (tau - 0.2))))
            c[f"degrau_{corpo}"] = round(max(1, 105 * self.p["raio"] * min(1, (tau - 0.25) / 0.7)))
        return c

    def medir(self, chutes=None):
        c = chutes or self.chutes()
        out = {}
        for corpo in CORPOS:
            plano = self.caso("parado", corpo)
            r = self.rampa_max(corpo, c[f"rampa_{corpo}"])
            # Tombar para trás é um limite do projeto; aqui só fica anotado.
            acima = self.rampa(corpo, r + 1) if r < RAMPA_MAX else None
            limite = self.rampa(corpo, r) if r >= 0 else None
            out.update({
                f"rampa_{corpo}": r,
                f"carga_erro_{corpo}": plano["carga_parado_N"] / (plano["massa"] * plano["gravidade"]) - 1,
                f"afunda_{corpo}": plano["afunda_parado_m"],
                f"patina_plano_{corpo}": plano["patinacao"],
                f"quebrou_plano_{corpo}": int(plano["quebrou"]),
                f"tombou_rampa_{corpo}": int(bool(acima and acima["quebrou"])),
                f"patina_limite_{corpo}": limite["patinacao"] if limite else "",
                f"torque_limite_{corpo}": limite["torque_medio"] if limite else "",
                f"torque_atolado_{corpo}": acima["torque_medio"] if acima else "",
            })
            out.update(self.medir_degrau(corpo, c[f"degrau_{corpo}"]))
        return out

    def medir_degrau(self, corpo, chute):
        d = self.degrau_max(corpo, chute)
        acima = self.degrau(corpo, d + 1) if d < self.teto_degrau() else None
        return {f"degrau_{corpo}": d, f"tombou_degrau_{corpo}": int(bool(acima and acima["quebrou"]))}

    def medir_degraus(self, chutes):
        return {k: v for c in CORPOS for k, v in self.medir_degrau(c, chutes[f"degrau_{c}"]).items()}


def em_paralelo(tarefas, procs, motor, rotulo):
    """tarefas: [(chave, função)]. Devolve {chave: resultado ou Falhou}; o que o
    fim do lote interrompeu fica de fora."""
    feitos, t0 = {}, time.monotonic()

    def uma(chave, f):
        try:
            feitos[chave] = f()
        except Falhou as e:
            feitos[chave] = e
        except mt.LoteEsgotado:
            return
        n = len(feitos)
        if n % 20 == 0 or n == len(tarefas):
            print(f"  {rotulo}: {n}/{len(tarefas)} · {motor.feitas} simuladas, {motor.do_cache} do cache · "
                  f"{time.monotonic() - t0:.0f} s", flush=True)

    with ThreadPoolExecutor(procs) as ex:
        for fut in [ex.submit(uma, k, f) for k, f in tarefas]:
            fut.result()
    return feitos


def gravar_csv(nome, linhas):
    if not linhas:
        return
    campos = list(dict.fromkeys(k for l in linhas for k in l))
    os.makedirs(DADOS, exist_ok=True)
    tmp = os.path.join(DADOS, nome + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, campos, restval="", lineterminator="\n")
        w.writeheader()
        for l in linhas:
            w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in l.items()})
    os.replace(tmp, os.path.join(DADOS, nome))


def projetos(meta, semente):
    aceitos, motivos, n = am.sortear(meta, semente)
    lista = [("pragyan", am.PRAGYAN)] + [(f"p{i:03d}", p) for i, p in enumerate(aceitos)]
    return lista, motivos, n


def fase_varredura(motor, procs, lista, nome="projetos.csv"):
    r = em_paralelo([(i, Projeto(motor, p).medir) for i, p in lista], procs, motor, "varredura")
    linhas = []
    for i, p in lista:
        if i in r:
            base = {"id": i, **p, "massa_roda": am.massa_roda(p)}
            linhas.append({**base, "falha": str(r[i])} if isinstance(r[i], Falhou) else {**base, "falha": "", **r[i]})
    if nome:
        gravar_csv(nome, linhas)
    return linhas, len(linhas) == len(lista)


def chutes_de(l):
    return {k: int(l[k]) for k in ("rampa_lua", "rampa_terra", "degrau_lua", "degrau_terra")}


def fase_monotonia(motor, procs, linhas):
    """Em 5 projetos, simula TODA a faixa em torno do limite: ±6° e ±4 cm."""
    escolhidos = analise.espalhados(linhas, 5)
    tarefas = []
    for l in escolhidos:
        P = Projeto(motor, {k: l[k] for k in am.FAIXAS})
        for corpo in CORPOS:
            lim = int(l[f"rampa_{corpo}"])
            tarefas += [((l["id"], "rampa", corpo, g), lambda P=P, c=corpo, g=g: P.rampa(c, g)["sobe"])
                        for g in range(max(0, lim - 6), min(RAMPA_MAX, lim + 6) + 1)]
            lim = int(l[f"degrau_{corpo}"])
            tarefas += [((l["id"], "degrau", corpo, h), lambda P=P, c=corpo, h=h: P.degrau(c, h)["sobe"])
                        for h in range(max(1, lim - 4), min(P.teto_degrau(), lim + 4) + 1)]
    r = em_paralelo(tarefas, procs, motor, "monotonia")
    out = []
    por_id = {l["id"]: l for l in escolhidos}
    for (i, tipo, corpo, x), _ in tarefas:
        if (i, tipo, corpo, x) in r and not isinstance(r[i, tipo, corpo, x], Falhou):
            lim = int(por_id[i][f"{tipo}_{corpo}"])
            sobe = r[i, tipo, corpo, x]
            out.append({"id": i, "tipo": tipo, "corpo": corpo, "valor": x, "limite_busca": lim, "sobe": int(sobe),
                        "contradiz": int(sobe != (x <= lim))})
    gravar_csv("monotonia.csv", out)
    return len(r) == len(tarefas)


NUMERICAS = {
    "célula pela metade": {"celula": 0.0025, "celula_degrau": 0.005},
    "16 sub-passos": {"subpassos": 16},
    "320 iterações": {"iteracoes": 320},
}


def fase_convergencia(motor, procs, linhas):
    escolhidos = analise.para_convergencia(linhas, 12)
    tarefas = [((l["id"], nome), lambda l=l, n=n: Projeto(motor, {k: l[k] for k in am.FAIXAS}, n).medir(chutes_de(l)))
               for nome, n in NUMERICAS.items() for l in escolhidos]
    r = em_paralelo(tarefas, procs, motor, "convergência")
    out = []
    por_id = {l["id"]: l for l in escolhidos}
    for (i, nome), _ in tarefas:
        if (i, nome) not in r:
            continue
        linha = {"id": i, "mudanca": nome, "falha": ""}
        if isinstance(r[i, nome], Falhou):
            linha["falha"] = str(r[i, nome])
        else:
            for k, v in chutes_de(por_id[i]).items():
                linha[f"{k}_base"], linha[k] = v, r[i, nome][k]
        out.append(linha)
    gravar_csv("convergencia.csv", out)
    return len(r) == len(tarefas)


def fase_solo(motor, procs, linhas):
    """Só a rampa: o degrau é contato rígido e não depende da tração do solo."""
    por_id = {l["id"]: l for l in linhas}
    pareto = analise.frente(analise.validos(linhas)[0], "rampa_lua")
    frente = [l["id"] for l in analise.espalhados(pareto, 4)]
    # e quem está na frente e ainda bate o Pragyan em tudo: é o que o dossiê destaca
    frente += [l["id"] for l in analise.melhores_que(pareto, por_id["pragyan"]) if l["id"] not in frente]
    tarefas, conj = [], [("pragyan", dict(SOLOS, **SOLO_UM))] + [(i, SOLOS) for i in frente if i != "pragyan"]
    for i, solos in conj:
        l = por_id[i]
        for nome, solo in solos.items():
            P = Projeto(motor, {k: l[k] for k in am.FAIXAS}, solo=solo)
            for corpo in CORPOS:
                tarefas.append(((i, nome, corpo), lambda P=P, c=corpo, l=l: P.rampa_max(c, int(l[f"rampa_{c}"]))))
    r = em_paralelo(tarefas, procs, motor, "solo")
    gravar_csv("solo.csv", [{"id": i, "solo": s, "corpo": c, "rampa": r[i, s, c]}
                            for (i, s, c), _ in tarefas if (i, s, c) in r and not isinstance(r[i, s, c], Falhou)])
    return len(r) == len(tarefas)


def ler_csv(nome):
    with open(os.path.join(DADOS, nome), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fase_degrau(motor, procs):
    """Refaz só os degraus sobre os CSV que já existem; as rampas ficam como
    estão. Grava só se todos os projetos saírem."""
    linhas = ler_csv("projetos.csv")
    medidos = [l for l in linhas if not l["falha"]]
    projeto = lambda l, n=None: Projeto(motor, {k: float(l[k]) for k in am.FAIXAS}, n)
    r = em_paralelo([(l["id"], lambda l=l: projeto(l).medir_degraus(
        {f"degrau_{c}": max(1, round(0.7 * float(l[f"degrau_{c}"]))) for c in CORPOS})) for l in medidos], procs, motor, "degrau")
    if len(r) < len(medidos):
        return False
    for l in medidos:
        l.update({"falha": str(r[l["id"]])} if isinstance(r[l["id"]], Falhou) else r[l["id"]])
    por_id = {l["id"]: l for l in linhas}

    conv = ler_csv("convergencia.csv")
    alvo = [l for l in conv if not l["falha"]]
    rc = em_paralelo([((l["id"], l["mudanca"]), lambda l=l: projeto(por_id[l["id"]], NUMERICAS[l["mudanca"]]).medir_degraus(
        {f"degrau_{c}": int(por_id[l["id"]][f"degrau_{c}"]) for c in CORPOS})) for l in alvo], procs, motor, "convergência")
    mono = [l for l in ler_csv("monotonia.csv") if l["tipo"] != "degrau"]
    faixa = []
    for i in dict.fromkeys(l["id"] for l in mono):
        for c in CORPOS:
            lim, P = int(por_id[i][f"degrau_{c}"]), projeto(por_id[i])
            faixa += [((i, c, h, lim), lambda P=P, c=c, h=h: P.degrau(c, h)["sobe"])
                      for h in range(max(1, lim - 4), min(P.teto_degrau(), lim + 4) + 1)]
    rm = em_paralelo(faixa, procs, motor, "monotonia")
    if len(rc) < len(alvo) or len(rm) < len(faixa):
        return False
    for l in alvo:
        x = rc[l["id"], l["mudanca"]]
        if isinstance(x, Falhou):
            l["falha"] = str(x)
        else:
            l.update({k: v for c in CORPOS for k, v in (
                (f"degrau_{c}_base", por_id[l["id"]][f"degrau_{c}"]), (f"degrau_{c}", x[f"degrau_{c}"]))})
    mono += [{"id": i, "tipo": "degrau", "corpo": c, "valor": h, "limite_busca": lim, "sobe": int(rm[i, c, h, lim]),
              "contradiz": int(rm[i, c, h, lim] != (h <= lim))} for (i, c, h, lim), _ in faixa if not isinstance(rm[i, c, h, lim], Falhou)]
    for nome, ls in (("projetos.csv", linhas), ("convergencia.csv", conv), ("monotonia.csv", mono)):
        gravar_csv(nome, ls)
    return True


def compilar():
    """Recompila se algum fonte for mais novo que o banco."""
    if not os.path.exists(BANCO) or os.path.getmtime(BANCO) < max(map(os.path.getmtime, FONTES)):
        subprocess.run([os.path.join(RAIZ, "tools/build_probe.sh"), "rover_probe"], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fase", default="tudo", choices=["tudo", "piloto", "varredura", "monotonia", "convergencia", "solo", "degrau"],
                    help="degrau: refaz só os degraus dos CSV salvos")
    ap.add_argument("--limite-min", type=float, help="para de começar simulações depois deste tempo")
    ap.add_argument("--procs", type=int, default=2, choices=range(1, 5))
    ap.add_argument("--tempo-limite", type=float, default=240, help="segundos por simulação")
    ap.add_argument("--refazer-falhas", action="store_true")
    a = ap.parse_args()

    compilar()
    prazo = time.monotonic() + 60 * a.limite_min if a.limite_min else None
    motor = mt.Motor(["nice", "-n", "10", BANCO], os.path.join(RAIZ, "build/explorador"), mt.hash_arquivos(FONTES),
                     a.tempo_limite, prazo, a.refazer_falhas)
    lista, motivos, n = projetos(META, SEMENTE)
    print(f"hipercubo de {n} pontos, semente {SEMENTE}: {len(lista) - 1} aceitos; recusados sem simular: {motivos}")

    def fim(completo):
        print(f"simulou {motor.feitas} casos ({motor.segundos:.0f} s de processo), {motor.do_cache} vieram do cache, "
              f"{motor.falhas} falhas novas")
        if not completo:
            print("INCOMPLETO: rode de novo para continuar")
        sys.exit(0 if completo else 3)

    if a.fase == "degrau":
        fim(fase_degrau(motor, a.procs))
    if a.fase == "piloto":
        t = time.monotonic()
        linhas, ok = fase_varredura(motor, a.procs, lista[:7], nome=None)
        for l in linhas:
            print("  " + " ".join(f"{k}={l[k]:.4g}" if isinstance(l.get(k), float) else f"{k}={l.get(k)}" for k in
                                  ("id", *am.FAIXAS, "rampa_lua", "rampa_terra", "degrau_lua", "degrau_terra", "falha")))
        print(f"{len(linhas)} projetos em {time.monotonic() - t:.0f} s")
        fim(ok)

    linhas, ok = fase_varredura(motor, a.procs, lista)
    linhas = analise.numerico(linhas)
    bons, fora = analise.validos(linhas)
    print(f"projetos: {len(linhas) - 1} medidos, {len([l for l in bons if l['id'] != 'pragyan'])} válidos; descartados: "
          f"{ {m: len(v) for m, v in fora.items()} }")
    if not ok or a.fase == "varredura":
        fim(ok)
    for nome, fase in (("monotonia", fase_monotonia), ("convergencia", fase_convergencia), ("solo", fase_solo)):
        if a.fase in ("tudo", nome):
            ok = fase(motor, a.procs, bons if nome == "monotonia" else linhas) and ok
    fim(ok)


if __name__ == "__main__":
    main()
