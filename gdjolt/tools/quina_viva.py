#!/usr/bin/env python3
"""Refaz os degraus do carro e do buggy com quina viva e compara com a quina do Jolt.

Uso, dentro de gdjolt/ (só biblioteca padrão):
    python3 tools/quina_viva.py            # roda o que falta e imprime o antes/depois
    python3 tools/quina_viva.py --tabelas  # também imprime as tabelas das páginas

O Jolt arredonda a aresta das caixas com até 50 mm de raio, e o degrau é uma
caixa. Cada série roda com essa quina (controle) e com --edge-radius=0.

Cada execução do banco é uma altura só. As linhas dela são gravadas assim que
ela termina, com o comando, e o que já está no CSV é pulado: pode ser
interrompido e chamado de novo. Tabelas em results/quina-viva/.
"""
import csv
import os
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from degrau_quasiestatico import degrau_max
from empurrao_eixos import CARROS

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANCO = "./build/tools/vehicle_probe"
SAIDA = os.path.join(RAIZ, "results", "quina-viva")
MEDIDAS = os.path.join(SAIDA, "medidas.csv")
LIMITES = os.path.join(SAIDA, "limites.csv")
PARALELO = 4                    # processos de um núcleo e poucos MB cada

MONTAGENS = ["lumped", "rocker", "bogie", "carro", "buggy"]
QUINAS = (50, 0)                # mm; 50 é o padrão do Jolt
CAMPOS = ["serie", "quina_mm", "subpassos", "altura_m", "montagem", "subiu", "travessia_s",
          "inclinacao_graus", "patinacao", "penetracao_m", "pulo_m_s", "comando"]
TESTADORES = 7                  # montagens por altura no --testers
ALTURAS_TESTERS = 5

LUA = "--gravity=1.62"
DEVAGAR = "--speed=0.1 --steps=7200"
MAIS_DEVAGAR = "--speed=0.05 --steps=14400"


# --------------------------------------------------------------------------
# a campanha
# --------------------------------------------------------------------------

def varreduras():
    """[(série, montagens, opções, alturas em cm, quinas)], por ordem de valor."""
    todas, dois = MONTAGENS, ["carro", "buggy"]
    cheia, baixa = range(5, 51), range(5, 36)
    s = [("terra-mu0.7", todas, "--friction=0.7", cheia, QUINAS),
         ("terra-mu1", todas, "", cheia, QUINAS)]
    for mu in ("0.4", "0.6", "0.8", "1"):
        s.append((f"devagar-mu{mu}", dois, f"--friction={mu} {DEVAGAR}", baixa, QUINAS))
    s += [("lua-mu1", todas, LUA, cheia, QUINAS),
          ("lua-mu0.7", todas, f"{LUA} --friction=0.7", cheia, QUINAS)]
    for t in (2200, 1100, 550):
        s.append((f"terra-dc{t}", MONTAGENS[1:], f"--motor-torque={t} --motor-free=3.0", cheia, QUINAS))
    for t in (550, 183, 92):
        s.append((f"lua-dc{t}", MONTAGENS[1:], f"--motor-torque={t} --motor-free=3.0 {LUA}", cheia, QUINAS))
    s.append(("terra-mu0.5", ["carro"], "--friction=0.5", cheia, QUINAS))
    for t in (2000, 1000):
        s.append((f"terra-constante{t}", ["carro"], f"--motor-torque={t}", cheia, QUINAS))
    for mu in ("0.4", "0.6", "1"):
        s.append((f"muito-devagar-mu{mu}", dois, f"--friction={mu} {MAIS_DEVAGAR}", baixa, (0,)))
    return s


def _resumos():
    """Casos do modo sem --sweep: patinação e trocas de caixa e de medidas."""
    casos = []
    for nome, g in (("terra", ""), ("lua", LUA)):
        for h in ("0", "0.20", "0.30"):
            casos.append((f"patinacao-{nome}", MONTAGENS, "all", h, f"--steps=720 {g}"))
    caixa = "--car-box=4.0,1.8"
    for nome, rig, op in [
            ("caixa-propria", "carro", ""), ("caixa-propria", "buggy", ""),
            ("caixa-do-modelo", "carro", "--car-box=3.38,1.38"), ("caixa-do-modelo", "buggy", "--car-box=3.38,1.38"),
            ("caixa-do-carro", "carro", caixa), ("caixa-do-carro", "buggy", caixa),
            ("caixa-do-buggy", "carro", "--car-box=3.56,1.418"), ("caixa-do-buggy", "buggy", "--car-box=3.56,1.418"),
            ("so-raio", "carro", f"{caixa} --car-radius=0.347"),
            ("so-bitola", "carro", f"{caixa} --car-track=0.709"),
            ("so-entre-eixos", "carro", f"{caixa} --car-axle=1.086"),
            ("tres-medidas", "carro", f"{caixa} --car-radius=0.347 --car-track=0.709 --car-axle=1.086")]:
        casos.append((nome, [rig], rig, "0.20", op))
    return casos


def _caso(serie, modo, quina, sub, linhas, opcoes):
    fim = f"--substeps={sub} --threads=0" + ("" if quina == 50 else " --edge-radius=0")
    return dict(serie=serie, modo=modo, quina_mm=quina, subpassos=sub, linhas=linhas,
                comando=" ".join(f"{BANCO} {opcoes} {fim}".split()))


def campanha():
    lista = []
    for sub in (8, 4, 16):
        for serie, rigs, op, alturas, quinas in varreduras():
            for quina in quinas:
                if sub == 16 and (quina != 0 or serie.startswith("muito-devagar")):
                    continue        # 16 só confere a quina viva
                rig = "all" if rigs == MONTAGENS else ",".join(rigs)
                for cm in alturas:
                    lista.append(_caso(serie, "sweep", quina, sub, len(rigs),
                                       f"--sweep --rig={rig} --sweep-min={cm} --sweep-max={cm} {op}"))
        for quina in QUINAS:
            lista.append(_caso("testadores", "testers", quina, sub, TESTADORES * ALTURAS_TESTERS, "--testers"))
            for serie, rigs, rig, h, op in _resumos():
                if sub != 16:
                    lista.append(_caso(serie, "resumo", quina, sub, len(rigs),
                                       f"--rig={rig} --quiet --step-height={h} {op}"))
    return lista


# --------------------------------------------------------------------------
# leitura da saída do banco
# --------------------------------------------------------------------------

def _num(texto):
    return texto.replace("°", "").replace("m/s", "").replace("m", "").strip()


def ler_varredura(saida):
    linhas = []
    for l in saida.splitlines():
        c = [p.strip() for p in l.split("|")]
        if len(c) != 6 or not c[0].endswith(" m"):
            continue
        for rig, v in zip(MONTAGENS, c[1:]):
            if v == "—":
                continue
            p = v.replace(" s ", " ").split()
            linhas.append(dict(altura_m=_num(c[0]), montagem=rig, subiu={"sim": 1, "NAO": 0}[p[0]],
                               travessia_s="" if p[1] == "—" else p[1], inclinacao_graus=_num(p[2])))
    return linhas


def ler_testadores(saida):
    linhas = []
    for l in saida.splitlines():
        c = [p.strip() for p in l.split("|")]
        if len(c) != 7 or not c[0].endswith(" m"):
            continue
        linhas.append(dict(altura_m=_num(c[0]), montagem=c[1], subiu={"sim": 1, "NAO": 0}[c[2]],
                           travessia_s="" if c[3] == "—" else c[3].split()[0], inclinacao_graus=_num(c[4]),
                           penetracao_m=_num(c[5]), pulo_m_s=_num(c[6])))
    return linhas


def ler_resumo(saida, altura):
    linhas = []
    for l in saida.splitlines():
        c = [p.strip() for p in l.split("|")]
        if len(c) == 8 and c[0] in MONTAGENS:
            linhas.append(dict(altura_m=f"{float(altura):.2f}", montagem=c[0], subiu={"sim": 1, "NAO": 0}[c[5]],
                               inclinacao_graus=_num(c[1]), patinacao="" if c[7] == "-1.00" else c[7]))
    return linhas


def rodar(caso):
    r = subprocess.run(caso["comando"].split(), cwd=RAIZ, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"{caso['comando']}\nsaiu com {r.returncode}: {r.stderr.strip()}")
    if caso["modo"] == "sweep":
        linhas = ler_varredura(r.stdout)
    elif caso["modo"] == "testers":
        linhas = ler_testadores(r.stdout)
    else:
        altura = next(a for a in caso["comando"].split() if a.startswith("--step-height=")).split("=")[1]
        linhas = ler_resumo(r.stdout, altura)
    if len(linhas) != caso["linhas"]:
        raise RuntimeError(f"{caso['comando']}\nesperava {caso['linhas']} linhas, li {len(linhas)}")
    fixos = {k: caso[k] for k in ("serie", "quina_mm", "subpassos", "comando")}
    return [{**fixos, **l} for l in linhas]


# --------------------------------------------------------------------------
# tabela que sabe retomar
# --------------------------------------------------------------------------

def ler(caminho=MEDIDAS):
    if not os.path.exists(caminho):
        return []
    with open(caminho, newline="", encoding="utf-8") as f:
        return [l for l in csv.DictReader(f) if l["comando"]]


def _gravar(caminho, campos, linhas):
    temporario = caminho + ".parcial"
    with open(temporario, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, campos, lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)
    os.replace(temporario, caminho)


def completar(casos, caminho=MEDIDAS, executar=rodar):
    """Roda o que falta. Grupo de linhas pela metade (corte no meio) é refeito."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    grupos = defaultdict(list)
    for l in ler(caminho):
        grupos[l["comando"]].append(l)
    prontos = {c["comando"] for c in casos if len(grupos[c["comando"]]) == c["linhas"]}
    faltam = [c for c in casos if c["comando"] not in prontos]
    if not faltam:
        return 0
    _gravar(caminho, CAMPOS, [l for c in casos if c["comando"] in prontos for l in grupos[c["comando"]]])
    with open(caminho, "a", newline="", encoding="utf-8") as f, ThreadPoolExecutor(PARALELO) as fila:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        for n, futuro in enumerate(as_completed([fila.submit(executar, c) for c in faltam]), 1):
            w.writerows(futuro.result())
            f.flush()
            if n % 200 == 0:
                print(f"  {n}/{len(faltam)}", file=sys.stderr, flush=True)
    # Ordem fixa, para o CSV não mudar de uma rodada para outra.
    grupos.clear()
    for l in ler(caminho):
        grupos[l["comando"]].append(l)
    _gravar(caminho, CAMPOS, [l for c in casos for l in grupos[c["comando"]]])
    return len(faltam)


# --------------------------------------------------------------------------
# limites
# --------------------------------------------------------------------------

def limite(subidas):
    """{altura: subiu} → (maior altura sem falha abaixo, alturas isoladas que subiram)."""
    maior, isoladas, falhou = None, [], False
    for h in sorted(subidas):
        if not subidas[h]:
            falhou = True
        elif falhou:
            isoladas.append(h)
        else:
            maior = h
    return maior, isoladas


def limites(linhas):
    """{(série, montagem, quina, sub-passos): (limite, isoladas, teto da busca)}, em cm."""
    subidas = defaultdict(dict)
    for l in linhas:
        if "--sweep" in l["comando"].split():
            chave = (l["serie"], l["montagem"], int(l["quina_mm"]), int(l["subpassos"]))
            subidas[chave][round(100 * float(l["altura_m"]))] = l["subiu"] == "1"
    return {k: (*limite(v), max(v)) for k, v in subidas.items()}


def _texto(v):
    if v is None:
        return ""
    lim, isoladas, teto = v
    base = "nenhum" if lim is None else f"{lim}+" if lim == teto else str(lim)
    return base + (f" (e {','.join(map(str, isoladas))})" if isoladas else "")


def salto(lims):
    """Maior mudança do limite ao dobrar os sub-passos, em cm (4→8 e 8→16)."""
    pares = [abs(a - b) for a, b in zip(lims, lims[1:]) if None not in (a, b)]
    return max(pares, default="")


def mu_da_conta(h, r, L, e):
    """Atrito que a conta de papel precisaria para dar o degrau h (m)."""
    lo, hi = 0.05, 3.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if min(degrau_max(r, L, m, e)) >= h else (m, hi)
    return hi


def tabela_limites(linhas):
    lim = limites(linhas)
    saida = []
    for serie, rigs, *_ in varreduras():
        for rig in rigs:
            q4, q8, q16 = (lim.get((serie, rig, 0, s)) for s in (4, 8, 16))
            dif = salto([q[0] if q else None for q in (q4, q8, q16)])
            saida.append(dict(serie=serie, montagem=rig,
                              jolt_s4=_texto(lim.get((serie, rig, 50, 4))), jolt_s8=_texto(lim.get((serie, rig, 50, 8))),
                              viva_s4=_texto(q4), viva_s8=_texto(q8), viva_s16=_texto(q16), salto_cm=dif))
    return saida


def imprimir(linhas):
    print("Maior degrau (cm) sem falha abaixo dele; entre parênteses, subidas isoladas acima. '+' = teto da busca.")
    print("'!' = com quina viva, o limite muda mais de 1 cm ao dobrar os sub-passos (4→8 ou 8→16).\n")
    print(f"{'série':22} {'montagem':8} | {'Jolt s4':22} | {'Jolt s8':22} | {'viva s4':22} | {'viva s8':22} | viva s16")
    for l in linhas:
        alerta = "!" if l["salto_cm"] not in ("", 0, 1) else " "
        print(f"{l['serie']:22} {l['montagem']:8} | {l['jolt_s4']:22} | {l['jolt_s8']:22} | {l['viva_s4']:22} | "
              f"{l['viva_s8']:22} | {l['viva_s16']} {alerta}")


def imprimir_conta(linhas):
    print("\nConta de papel contra o banco a 0,1 m/s, 8 sub-passos (m), e o atrito que a conta precisaria:")
    lim = limites(linhas)
    for mu in ("0.4", "0.6", "0.8", "1"):
        for rig, (r, L, e) in CARROS.items():
            partes = [f"mu {mu} {rig}: conta {min(degrau_max(r, L, float(mu), e)):.3f}"]
            for quina in QUINAS:
                h = lim[f"devagar-mu{mu}", rig, quina, 8][0] / 100
                m = mu_da_conta(h, r, L, e)
                partes.append(f"quina {quina} mm: {h:.2f}, mu {m:.2f} ({100 * (m / float(mu) - 1):+.0f}%)")
            print("  " + " | ".join(partes))


def imprimir_tabelas(linhas):
    """As medidas que não são limite, lado a lado: 50 mm → viva."""
    grupos = defaultdict(dict)
    for l in linhas:
        if "--sweep" in l["comando"].split() and l["altura_m"] not in ("0.10", "0.20", "0.30", "0.35", "0.40", "0.50"):
            continue
        grupos[l["serie"], l["altura_m"], l["montagem"]][int(l["quina_mm"]), int(l["subpassos"])] = l
    campos = ["subiu", "travessia_s", "inclinacao_graus", "patinacao", "penetracao_m", "pulo_m_s"]
    for (serie, h, rig), casos in grupos.items():
        partes = []
        for (quina, sub), l in sorted(casos.items(), key=lambda x: (-x[0][0], x[0][1])):
            partes.append(f"q{quina} s{sub}: " + " ".join(l[c] for c in campos if l[c]))
        print(f"{serie} {h} {rig} | " + " | ".join(partes))


def main():
    if not os.path.exists(os.path.join(RAIZ, BANCO)):
        sys.exit("falta o banco: JOLT_ROOT=build/abi bash tools/build_probe.sh vehicle_probe")
    n = completar(campanha())
    print(f"{n} execuções novas; {len(campanha())} na campanha\n")
    linhas = ler()
    resumo = tabela_limites(linhas)
    _gravar(LIMITES, list(resumo[0]), resumo)
    imprimir(resumo)
    imprimir_conta(linhas)
    if "--tabelas" in sys.argv:
        print()
        imprimir_tabelas(linhas)


if __name__ == "__main__":
    main()
