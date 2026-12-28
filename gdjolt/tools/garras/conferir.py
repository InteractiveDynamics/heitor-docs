#!/usr/bin/env python3
"""Confere a garra do solo. De gdjolt/:

    JOLT_ROOT=build/abi python3 tools/garras/conferir.py          # as duas partes
    JOLT_ROOT=build/abi python3 tools/garras/conferir.py --parte zero
    python3 tools/garras/conferir.py --parte roda

zero  Compila o banco do commit de ontem em build/garras/base/ e compara a saída
      byte a byte (como `cmp`) com a do banco de agora, sem opção e com garra e
      motor em zero. Sai com 1 se algum byte mudar.
roda  Uma roda isolada: contra os ensaios publicados, e a tendência com a altura
      e com o número. Escreve dados/roda_*.csv.
"""
import argparse
import csv
import json
import os
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # gdjolt/
BANCO = os.path.join(RAIZ, "build/tools/rover_probe")
BASE = os.path.join(RAIZ, "build/garras/base")
COMMIT = "1f6d359"  # o explorador de ontem, antes da garra
DADOS = os.path.join(AQUI, "dados")
PROCS = 4  # cada processo usa ~50 MB

# Sem as 160 iterações o p044 explode e o banco cai, ontem também.
P044 = ["--iteracoes=160", "--roda-raio=0.1315", "--roda-largura=0.05125", "--massa=14.37", "--entre-eixos=0.9724", "--cm=0.19075", "--torque=2.627"]
MODOS = {
    "celula": ["celula"], "celula csv": ["celula", "--csv"], "parado": ["parado"],
    "rampa": ["rampa", "--faixa=10,20,10"], "rampa csv": ["rampa", "--faixa=15,15,1", "--csv"],
    "chegada csv": ["chegada", "--faixa=15,15,1", "--csv"], "detalhe": ["detalhe", "--faixa=15,15,1"], "degrau": ["degrau"],
    "json parado": ["parado", "--json", "--cell=0.005", "--iteracoes=160"],
    "json rampa": ["rampa", "--json", "--faixa=17,17,1", "--cell=0.005", "--iteracoes=160"],
    "json degrau": ["degrau", "--json", "--altura=0.09", "--iteracoes=160"],
}


def compilar_base():
    alvo = os.path.join(BASE, "build/tools/rover_probe")
    if os.path.exists(alvo):
        return alvo
    os.makedirs(BASE, exist_ok=True)
    tar = subprocess.run(["git", "archive", COMMIT, "src", "tools"], cwd=RAIZ, check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", BASE], input=tar, check=True)
    amb = dict(os.environ, JOLT_BUILD=os.path.join(RAIZ, "build/jolt"),
               JOLT_ROOT=os.path.abspath(os.environ.get("JOLT_ROOT", os.path.join(RAIZ, "build/abi"))))
    subprocess.run([os.path.join(BASE, "tools/build_probe.sh"), "rover_probe"], env=amb, check=True, stdout=subprocess.DEVNULL)
    return alvo


def rodar(banco, args):
    p = subprocess.run([banco, *args], capture_output=True, timeout=300)
    return p.returncode, p.stdout, p.stderr


def parte_zero():
    base = compilar_base()
    casos = [(f"{m} · {nome} · g={g}", a + pr + [f"--gravity={g}"]) for m, a in MODOS.items()
             for nome, pr in (("pragyan", []), ("p044", P044)) for g in ("1.62", "9.81")]
    zeros = ["--garra-altura=0", "--garra-numero=12", "--massa-motor=0"]

    def um(caso):
        nome, a = caso
        b = rodar(base, a)
        return nome, b[0] == 0 and len(b[1]) > 0, b == rodar(BANCO, a), b == rodar(BANCO, a + zeros)

    with ThreadPoolExecutor(PROCS) as ex:
        r = list(ex.map(um, casos))
    ruins = [x for x in r if not all(x[1:])]
    for nome, rodou, sem, zero in ruins:
        print(f"  DIFERENTE {nome}: base rodou={rodou}, sem opção={sem}, garra zero={zero}")
    # Contraprova: a mesma comparação tem que acusar a garra ligada.
    a = MODOS["json parado"]
    acusa = rodar(BANCO, a)[1] != rodar(BANCO, a + ["--garra-altura=0.008"])[1]
    print(f"garra zero: {len(r) - len(ruins)}/{len(r)} casos idênticos ao commit {COMMIT}, sem opção e com garra e motor em 0; "
          f"garra de 8 mm muda a saída: {'sim' if acusa else 'NÃO'}")
    return not ruins and acusa


def roda(e, modelo=None, h=None, n=None, celula=0.005, s=None):
    h, n = float(e["garra_altura"]) if h is None else h, int(e["garra_numero"]) if n is None else n
    a = ["roda", f"--cell={celula}", "--speed=0.05", f"--roda-raio={e['raio']}", f"--roda-largura={e['largura']}", f"--carga={e['carga']}",
         f"--patinacao={e['patinacao'] if s is None else s}", *(f"--solo-{k}={e[k]}" for k in ("n", "kc", "kphi", "c", "phi", "K"))]
    if modelo:
        a += [f"--garra-altura={h}", f"--garra-numero={n}", f"--garra-modelo={modelo}"]
    cod, saida, erro = rodar(BANCO, a)
    if cod:
        raise RuntimeError(f"{' '.join(a)}: saída {cod}: {saida.decode()} {erro.decode()}")
    return json.loads(saida)


def gravar(nome, linhas):
    os.makedirs(DADOS, exist_ok=True)
    with open(os.path.join(DADOS, nome), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in l.items()} for l in linhas)


# O Pragyan na Lua: um sexto do peso em cada roda, solo padrão do banco.
PRAGYAN = {"raio": 0.085, "largura": 0.069, "carga": 7.02, "garra_altura": 0.008, "garra_numero": 12,
           "n": 1, "kc": 1400, "kphi": 820000, "c": 170, "phi": 35, "K": 0.0178}


def parte_roda():
    with open(os.path.join(DADOS, "ensaios_publicados.csv"), encoding="utf-8") as f:
        ens = list(csv.DictReader(f))
    lisa = {(e["fonte"], float(e["patinacao"])): e for e in ens if int(e["garra_numero"]) == 0}
    garra = {(e["fonte"], float(e["patinacao"])): e for e in ens if int(e["garra_numero"]) > 0}
    pares = sorted(k for k in garra if k in lisa)
    alturas, numeros = (0, 0.002, 0.004, 0.008, 0.012, 0.016), (0, 3, 6, 12, 18, 24, 30, 36, 48, 80)
    tarefas = {}
    for k in pares:
        tarefas[k, None] = lambda k=k: roda(lisa[k])
        for m in ("bekker", "arco"):
            tarefas[k, m] = lambda k=k, m=m: roda(garra[k], m)
    for m in ("bekker", "arco"):
        for s in (0.2, 0.6):
            for h in alturas:
                tarefas["altura", m, s, h] = lambda m=m, s=s, h=h: roda(PRAGYAN, m, h=h, s=s)
            for n in numeros:
                tarefas["numero", m, s, n] = lambda m=m, s=s, n=n: roda(PRAGYAN, m, n=n, s=s)
    with ThreadPoolExecutor(PROCS) as ex:
        r = dict(zip(tarefas, ex.map(lambda f: f(), tarefas.values())))

    linhas, erros = [], {}
    for k in pares:
        medido = float(garra[k]["tracao"]) - float(lisa[k]["tracao"])
        l = {"fonte": k[0], "patinacao": k[1], "tracao_lisa_ensaio": float(lisa[k]["tracao"]), "tracao_lisa": r[k, None]["tracao_N"],
             "afunda_lisa_ensaio": float(lisa[k]["afunda"]), "afunda_lisa": r[k, None]["afunda_m"], "ganho_ensaio": medido}
        for m in ("bekker", "arco"):
            g = r[k, m]["tracao_N"] - r[k, None]["tracao_N"]
            l[f"ganho_{m}"] = g
            l[f"erro_{m}"] = g / medido - 1 if medido else ""
            if medido and k[1] > 0:
                erros.setdefault((k[0], m), []).append(abs(g / medido - 1))
        linhas.append(l)
    gravar("roda_ensaio.csv", linhas)
    print("ganho de tração da garra, N (com garra − lisa):")
    for l in linhas:
        print(f"  {l['fonte']:20s} s={l['patinacao']:.1f}  ensaio {l['ganho_ensaio']:5.1f}  bekker {l['ganho_bekker']:5.1f}  arco {l['ganho_arco']:5.1f}"
              f"   | lisa: ensaio {l['tracao_lisa_ensaio']:5.1f}, banco {l['tracao_lisa']:5.1f}")
    med = {k: statistics.median(v) for k, v in erros.items()}
    for (f, m), v in sorted(med.items()):
        print(f"  erro mediano do ganho, {f}, {m}: {100 * v:.0f} %")
    a, b = med["ding2011", "arco"], med["ding2011", "bekker"]
    print(f"fórmula pela regra da SPEC (Ding, menor erro; empate de até 10 % fica com bekker): {'arco' if b - a > 0.10 else 'bekker'}")

    tend, ok = [], True
    for eixo, xs in (("altura", alturas), ("numero", numeros)):
        for m in ("bekker", "arco"):
            for s in (0.2, 0.6):
                ys = [r[eixo, m, s, x]["tracao_N"] for x in xs]
                tend += [{"eixo": eixo, "modelo": m, "patinacao": s, "valor": x, "tracao": y,
                          "torque": r[eixo, m, s, x]["torque_Nm"], "afunda": r[eixo, m, s, x]["afunda_m"]} for x, y in zip(xs, ys)]
                sobe = all(q >= p - 0.005 for p, q in zip(ys, ys[1:]))
                ok &= sobe
                print(f"  {eixo:6s} {m:6s} s={s}: " + " ".join(f"{y:.2f}" for y in ys) + ("" if sobe else "  CAI"))
    gravar("roda_tendencia.csv", tend)
    print(f"tração nunca cai com altura nem número: {'sim' if ok else 'NÃO'}")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parte", choices=["zero", "roda", "tudo"], default="tudo")
    a = ap.parse_args()
    ok = True
    if a.parte in ("zero", "tudo"):
        ok &= parte_zero()
    if a.parte in ("roda", "tudo"):
        ok &= parte_roda()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
