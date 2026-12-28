#!/usr/bin/env python3
"""Quanto o outro eixo empurra a roda no degrau: mede no Jolt e compara com a conta.

Uso, dentro de gdjolt/ (só biblioteca padrão):
    python3 tools/empurrao_eixos.py limites    # acha o degrau máximo de cada caso, 1 mm
    python3 tools/empurrao_eixos.py duracao    # repete logo acima do limite com o dobro do tempo
    python3 tools/empurrao_eixos.py medir      # forças no limite e 1 mm acima
    python3 tools/empurrao_eixos.py comparar   # põe o medido na conta, termo a termo

`limites` e `medir` gravam linha a linha e pulam o que já está pronto: podem ser
interrompidos e chamados de novo. Tabelas em results/empurrao-eixos/.

Plano da conta: z para a frente, y para cima, forças divididas pelo peso.
"""
import csv
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import degrau_quasiestatico as publicada

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANCO = os.path.join(RAIZ, "build", "tools", "vehicle_probe")
BRUTOS = os.path.join(RAIZ, "build", "empurrao")
SAIDA = os.path.join(RAIZ, "results", "empurrao-eixos")

G = 9.81
MASSA = 1500.0
MASSA_RODA = 50.0
PESO = MASSA * G
AMORTECIMENTO = 0.05            # 1/s, padrão de corpo do Jolt
FACE = 6.0                      # z da face do degrau no banco
CARROS = {                      # r, entre-eixos, altura do CM acima dos eixos
    "carro": (0.30, 2.80, 0.32),
    "buggy": (0.347, 2.172, 0.32),
}
CAMPOS_CASO = ["rig", "mu", "quina_mm", "vel", "mola_hz", "folga_mm", "cache"]


# --------------------------------------------------------------------------
# os casos: uma coisa muda por vez em relação à referência
# --------------------------------------------------------------------------

def caso(rig, mu=1.0, quina_mm=50.0, vel=0.1, mola_hz=1.5, folga_mm=20.0, cache=1):
    return dict(rig=rig, mu=mu, quina_mm=quina_mm, vel=vel, mola_hz=mola_hz, folga_mm=folga_mm, cache=cache)


def casos():
    lista = []
    for rig in CARROS:
        for mu in (1.0, 0.8, 0.6):
            for quina in (50.0, 25.0, 0.0):
                lista.append(caso(rig, mu, quina))
            for quina in (50.0, 0.0):
                lista.append(caso(rig, mu, quina, cache=0))
        for quina in (50.0, 0.0):
            lista.append(caso(rig, quina_mm=quina, vel=0.05))
            lista.append(caso(rig, quina_mm=quina, mola_hz=3.0))
            lista.append(caso(rig, quina_mm=quina, mola_hz=15.0))
            lista.append(caso(rig, quina_mm=quina, folga_mm=1.0))
    return lista


def chave(c):
    return (c["rig"],) + tuple(float(c[k]) for k in CAMPOS_CASO[1:])


def comando(c, h_mm, forcas=None, vezes=1):
    passos = round(vezes * 5880 * 0.1 / c["vel"])   # 98 s a 0,1 m/s; o dobro na metade da velocidade
    args = [BANCO, f"--rig={c['rig']}", f"--friction={c['mu']:g}", f"--speed={c['vel']:g}",
            "--substeps=4", f"--steps={passos}", "--quiet", f"--step-height={h_mm / 1000:.3f}",
            f"--edge-radius={c['quina_mm'] / 1000:g}", f"--slop={c['folga_mm'] / 1000:g}",
            f"--spring-hz={c['mola_hz']:g}"]
    if not float(c["cache"]):
        args.append("--no-contact-cache")
    if forcas:
        args.append(f"--forces={forcas}")
    return args


def subiu(c, h_mm, forcas=None, vezes=1):
    r = subprocess.run(comando(c, h_mm, forcas, vezes), capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"banco saiu com {r.returncode}: {r.stderr.strip()}")
    linha = [l for l in r.stdout.splitlines() if l.startswith(c["rig"] + " ") and l.count("|") == 7]
    if len(linha) != 1:
        raise RuntimeError("não achei a linha do resumo na saída do banco")
    return linha[0].split("|")[5].strip() == "sim"


# --------------------------------------------------------------------------
# tabelas que sabem retomar
# --------------------------------------------------------------------------

def ler(nome):
    caminho = os.path.join(SAIDA, nome)
    if not os.path.exists(caminho):
        return []
    with open(caminho, newline="") as f:
        return list(csv.DictReader(f))


def _um_nucleo(livres):
    """Prende a thread (e o banco que ela chama) num núcleo só. O Jolt dá o mesmo
    resultado, byte a byte, e as execuções param de disputar os núcleos."""
    try:
        os.sched_setaffinity(0, {livres.pop()})
    except (AttributeError, IndexError, OSError):
        pass


def completar(nome, campos, pendentes, trabalho, paralelo=6, saida=None):
    """Roda `trabalho(c)` para cada pendente e grava as linhas assim que ficam prontas."""
    destino = saida or SAIDA
    os.makedirs(destino, exist_ok=True)
    caminho = os.path.join(destino, nome)
    novo = not os.path.exists(caminho) or os.path.getsize(caminho) == 0
    livres = list(range(os.cpu_count() or 1))
    with open(caminho, "a", newline="") as f, \
            ThreadPoolExecutor(paralelo, initializer=_um_nucleo, initargs=(livres,)) as fila:
        w = csv.DictWriter(f, campos, lineterminator="\n")
        if novo:
            w.writeheader()
        for futuro in as_completed([fila.submit(trabalho, c) for c in pendentes]):
            w.writerows(futuro.result())
            f.flush()


def faltam(lista, linhas):
    prontos = {chave(l) for l in linhas}
    return [c for c in lista if chave(c) not in prontos]


# --------------------------------------------------------------------------
# limites
# --------------------------------------------------------------------------

def achar_limite(teste, lo=20, hi=600):
    """Maior h (mm) que sobe, por bisseção; confere vizinhos dos dois lados."""
    if not teste(lo) or teste(hi):
        raise RuntimeError(f"o limite não está entre {lo} e {hi} mm")
    a, b = lo, hi
    while b - a > 1:
        m = (a + b) // 2
        if teste(m):
            a = m
        else:
            b = m
    fora = [a + d for d in (-10, -5, -2, 2, 5, 10) if teste(a + d) != (d < 0)]
    return a, fora


def limites():
    def trabalho(c):
        h, fora = achar_limite(lambda mm: subiu(c, mm))
        print(f"  {c} -> {h} mm {'FORA DE ORDEM ' + str(fora) if fora else ''}", flush=True)
        return [dict(c, limite_mm=h, vizinhos_fora_de_ordem=" ".join(map(str, fora)))]
    completar("limites.csv", CAMPOS_CASO + ["limite_mm", "vizinhos_fora_de_ordem"],
              faltam(casos(), ler("limites.csv")), trabalho)


def duracao():
    """O limite depende de quanto se espera? Dobra a duração logo acima dele."""
    lim = [l for l in ler("limites.csv") if chave(l)[2] == 50.0 and chave(l)[3:6] == (0.1, 1.5, 20.0)]

    def trabalho(l):
        c = dict(l, **{k: float(l[k]) for k in CAMPOS_CASO[1:]})
        h = int(l["limite_mm"])
        extra = [d for d in (1, 2, 3, 5, 8) if subiu(c, h + d, vezes=2)]
        return [{**{k: l[k] for k in CAMPOS_CASO}, "limite_mm": h, "sobem_no_dobro_do_tempo": " ".join(f"+{d}" for d in extra)}]
    completar("duracao.csv", CAMPOS_CASO + ["limite_mm", "sobem_no_dobro_do_tempo"],
              faltam(lim, ler("duracao.csv")), trabalho)
    for l in ler("duracao.csv"):
        print(l)


# --------------------------------------------------------------------------
# medir
# --------------------------------------------------------------------------

def ler_forcas(caminho):
    """CSV do --forces -> {'diant': [...], 'tras': [...]}, com os mesmos instantes."""
    eixos = {"diant": [], "tras": []}
    with open(caminho, newline="") as f:
        for l in csv.DictReader(f):
            eixo = l.pop("eixo")
            eixos[eixo].append({k: float(v) for k, v in l.items()})
    return eixos


def janela_travado(eixos, dur=1.0):
    """Último segundo com a roda traseira presa na quina: índices [i0, i1).

    Rente ao limite o carro às vezes escapa depois de muito tempo preso e o ensaio
    acaba com a roda no meio da subida. Aí a janela termina 0,2 s antes da última
    vez em que a roda tocou o piso, e nunca começa antes de ela tocar a quina.
    """
    linhas = eixos["tras"]
    dt = linhas[1]["t"] - linhas[0]["t"]
    corte = 0.01 * PESO / 2
    i1 = len(linhas)
    if escapou(eixos):
        i1 = max(i for i, l in enumerate(linhas) if l["piso_n"] > corte) + 1 - round(0.2 / dt)
    tocou = next((i for i, l in enumerate(linhas) if l["quina_n"] > corte), 0)
    return max(0, min(tocou, i1 - 1), i1 - round(dur / dt)), i1


def escapou(eixos):
    """A traseira largou o piso de vez: no fim do ensaio está > 2 cm acima dele."""
    linhas = eixos["tras"]
    ultimo = next((l for l in reversed(linhas) if l["piso_n"] > 0.01 * PESO / 2), linhas[-1])
    return linhas[-1]["roda_y"] > ultimo["roda_y"] + 0.02


def janela_subindo(eixos, eixo, dur=0.1):
    """A partir do instante em que o eixo, na quina, larga o piso (< 1% da carga dele)."""
    linhas = eixos[eixo]
    corte = 0.01 * PESO / 2
    for i, l in enumerate(linhas):
        if l["quina_n"] > corte and l["quina_ny"] < 0.99 and l["piso_n"] < corte:
            i1 = i
            while i1 < len(linhas) and linhas[i1]["t"] < l["t"] + dur - 1e-9:
                i1 += 1
            return i, i1
    return None


def resumir(eixos, sobe, janela):
    """Médias da janela para quem sobe e para o outro eixo, mais o pior resíduo."""
    i0, i1 = janela
    outro = "diant" if sobe == "tras" else "tras"

    def media(eixo, col):
        return sum(l[col] for l in eixos[eixo][i0:i1]) / (i1 - i0)

    m = {"t0": eixos[sobe][i0]["t"], "dur": (i1 - i0) * (eixos[sobe][1]["t"] - eixos[sobe][0]["t"])}
    for nome, eixo in (("sobe", sobe), ("outro", outro)):
        for col in ("quina_n", "quina_t", "quina_nz", "quina_ny", "piso_n", "piso_t",
                    "junta_z", "junta_y", "mola", "batente", "torque", "roda_z", "roda_y"):
            m[f"{nome}_{col}"] = media(eixo, col)
    for col in ("cm_z", "cm_y", "arfagem", "cm_az", "cm_ay", "chassi_contato"):
        m[col] = media(sobe, col)
    dt = eixos[sobe][1]["t"] - eixos[sobe][0]["t"]
    m["cm_vz"] = (eixos[sobe][i1 - 1]["cm_z"] - eixos[sobe][i0]["cm_z"]) / ((i1 - 1 - i0) * dt)
    for col in ("res_roda", "res_chassi", "res_carro"):
        vals = [l[col] for l in eixos[sobe][i0:i1]]
        m[f"{col}_med"], m[f"{col}_max"] = sum(vals) / len(vals), max(vals)
    return m


def medir():
    """Roda cada caso no limite (sobe) e 1 mm acima (trava) e resume as janelas."""
    os.makedirs(BRUTOS, exist_ok=True)
    lim = [dict(l, **{k: float(l[k]) for k in CAMPOS_CASO[1:]}) for l in ler("limites.csv")]

    def trabalho(c):
        linhas = []
        nome = "_".join(str(x) for x in chave(c))
        for situacao, h in (("subindo", int(c["limite_mm"])), ("travado", int(c["limite_mm"]) + 1)):
            bruto = os.path.join(BRUTOS, f"{nome}_{situacao}.csv")
            passou = subiu(c, h, bruto)
            if passou != (situacao == "subindo"):
                raise RuntimeError(f"{nome}: resultado diferente do limite gravado")
            eixos = ler_forcas(bruto)
            if situacao == "travado":
                janelas = [("tras", 1.0, janela_travado(eixos))]
            else:
                janelas = [(e, d, janela_subindo(eixos, e, d)) for e in ("diant", "tras") for d in (0.05, 0.1, 0.2)]
            for eixo, dur, jan in janelas:
                if jan is None:
                    print(f"  {nome}: {eixo} nunca largou o piso na quina", flush=True)
                    continue
                linhas.append({**{k: c[k] for k in CAMPOS_CASO}, "h_mm": h, "situacao": situacao,
                               "escapou": int(situacao == "travado" and escapou(eixos)),
                               "eixo": eixo, "janela_s": dur,
                               **{k: f"{v:.6g}" for k, v in resumir(eixos, eixo, jan).items()}})
            os.remove(bruto)    # 10 MB por ensaio; o comando refaz
        print(f"  {nome}", flush=True)
        return linhas

    pend = faltam(lim, ler("medidas.csv"))
    if not pend:
        return
    # Os nomes das colunas saem do próprio resumo; um CSV mínimo basta.
    zero = {k: 0.0 for k in COLUNAS_BRUTAS}
    falso = {e: [dict(zero, t=0.0), dict(zero, t=1.0)] for e in ("diant", "tras")}
    campos = CAMPOS_CASO + ["h_mm", "situacao", "escapou", "eixo", "janela_s"] + list(resumir(falso, "tras", (0, 2)))
    completar("medidas.csv", campos, pend, trabalho)


COLUNAS_BRUTAS = ("quina_n quina_t quina_nz quina_ny piso_n piso_t junta_z junta_y mola batente torque "
                  "roda_z roda_y cm_z cm_y arfagem cm_az cm_ay chassi_contato res_roda res_chassi res_carro").split()


# --------------------------------------------------------------------------
# a conta geral
# --------------------------------------------------------------------------

def pose_rigida(h, fase, L, r, e):
    """Centros das rodas e do CM do carro sem mola nem afundamento, com a roda
    que sobe ainda na altura do piso e z = 0 no centro dela."""
    if fase == "diant":
        return {"sobe": (0.0, r), "outro": (-L, r), "cm": (-L / 2, r + e)}
    sb = h / L
    cb = math.sqrt(1.0 - sb * sb)
    return {"sobe": (0.0, r), "outro": (L * cb, r + h),
            "cm": (L * cb / 2 - e * sb, r + h / 2 + e * cb)}


NEUTRO = dict(rho=0.0, afunda_quina=0.0, d_sobe_y=0.0, d_outro=(0.0, 0.0), d_cm=(0.0, 0.0),
              d_angulo=0.0, mu_sobe=None, mu_outro=None, acel=(0.0, 0.0), piso=(0.0, 0.0))


def equilibrio(h, fase, r, L, mu, e, **termos):
    """Forças (em pesos do carro) com a roda na quina e o atrito dela no limite.

    Três equações (z, y e momento) e três incógnitas: normal na quina, normal e
    tração do outro eixo. Devolve também quanto o outro eixo PODE empurrar.
    """
    t = {**NEUTRO, **termos}
    if h >= 2 * r or (fase == "tras" and h >= L):
        return None
    mu1 = mu if t["mu_sobe"] is None else t["mu_sobe"]
    mu2 = mu if t["mu_outro"] is None else t["mu_outro"]
    p = pose_rigida(h, fase, L, r, e)
    ys = p["sobe"][1] + t["d_sobe_y"]
    zo, yo = (p["outro"][k] + t["d_outro"][k] for k in (0, 1))
    zg, yg = (p["cm"][k] + t["d_cm"][k] for k in (0, 1))

    # A quina é um arco de raio rho com centro rho abaixo do topo; acima da
    # altura do centro da roda, o contato vira parede (normal horizontal).
    ny = min(1.0, max(0.0, (ys - (h - t["rho"])) / (r + t["rho"] - t["afunda_quina"])))
    # O ponto de contato é o da geometria mesmo quando a normal guardada pelo Jolt
    # girou: é o que faz o momento medido em torno do CM fechar em zero.
    c1 = (r * math.sqrt(1.0 - ny * ny), ys - r * ny)
    if t["d_angulo"]:       # a normal que o Jolt usou, mais deitada que a geometria
        ny = math.cos(math.acos(ny) - t["d_angulo"])
    nz = -math.sqrt(1.0 - ny * ny)
    f1 = (nz + mu1 * ny, ny - mu1 * nz)                 # normal + atrito, por unidade de N1
    c2 = (zo, yo - r)
    piso_z, piso_y = t["piso"]                          # o que ainda resta de apoio no piso
    rz = t["acel"][0] - piso_z
    ry = 1.0 + t["acel"][1] - piso_y
    # Momento em torno do CM; o piso age embaixo da roda que sobe.
    m1 = (c1[0] - zg) * f1[1] - (c1[1] - yg) * f1[0]
    mp = (0.0 - zg) * piso_y - (ys - r - yg) * piso_z
    # f1z·N1 + T2 = rz ; f1y·N1 + N2 = ry ; m1·N1 + (c2z−zg)·N2 − (c2y−yg)·T2 + mp = 0
    a, b = c2[0] - zg, c2[1] - yg
    det = m1 - a * f1[1] + b * f1[0]
    if abs(det) < 1e-12:
        return None
    n1 = (-mp - a * ry + b * rz) / det
    n2 = ry - n1 * f1[1]
    t2 = rz - n1 * f1[0]
    return dict(n1=n1, n2=n2, t2=t2, pode=mu2 * n2, ny=ny)


def cabe(h, fase, r, L, mu, e, **termos):
    q = equilibrio(h, fase, r, L, mu, e, **termos)
    return q is not None and q["n1"] >= 0 and q["n2"] >= 0 and q["t2"] <= q["pode"] + 1e-12


def altura(fase, r, L, mu, e, **termos):
    """Degrau máximo da fase, em metros."""
    # Sobe até a primeira altura que não cabe e refina: com termos medidos a conta
    # pode voltar a "caber" bem acima, onde eles já não valem.
    h, passo = 0.0, 0.002
    while h < 2.0 and cabe(h + passo, fase, r, L, mu, e, **termos):
        h += passo
    a, b = h, h + passo
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if cabe(m, fase, r, L, mu, e, **termos) else (a, m)
    return a


def altura_da_roda(p, w, mu, r, rho=0.0):
    """Roda sozinha com empurrão p e carga w (deducao.md, item 6): h máximo."""
    angulo = min(math.pi / 2, math.atan(mu) + math.atan2(p, w))
    return (r + rho) * (1.0 - math.cos(angulo))


# --------------------------------------------------------------------------
# comparar
# --------------------------------------------------------------------------

def termos_medidos(m):
    """Traduz uma linha de medidas.csv (floats) para os termos da conta geral."""
    r, L, e = CARROS[m["rig"]]
    h, rho = m["h_mm"] / 1000, m["quina_mm"] / 1000
    rig = pose_rigida(h, m["eixo"], L, r, e)
    z0 = m["sobe_roda_z"]
    # Distância do centro da roda ao centro do arco da quina (ou à quina viva).
    dist = math.hypot(FACE + rho - z0, m["sobe_roda_y"] - (h - rho))
    geometria = math.atan2(FACE + rho - z0, m["sobe_roda_y"] - (h - rho))
    jolt = math.atan2(-m["sobe_quina_nz"], m["sobe_quina_ny"])
    return {
        "quina": dict(rho=rho),
        "afundamento": dict(afunda_quina=r + rho - dist, d_sobe_y=m["sobe_roda_y"] - r),
        "pose": dict(d_outro=(m["outro_roda_z"] - z0 - rig["outro"][0], m["outro_roda_y"] - rig["outro"][1]),
                     d_cm=(m["cm_z"] - z0 - rig["cm"][0], m["cm_y"] - rig["cm"][1])),
        "normal": dict(d_angulo=geometria - jolt),
        "atrito": dict(mu_sobe=m["sobe_quina_t"] / m["sobe_quina_n"],
                       mu_outro=(m["outro_quina_t"] + m["outro_piso_t"]) / (m["outro_quina_n"] + m["outro_piso_n"])),
        "movimento": dict(acel=((m["cm_az"] + AMORTECIMENTO * m["cm_vz"]) / G, m["cm_ay"] / G)),
        "piso": dict(piso=(m["sobe_piso_t"] / PESO, m["sobe_piso_n"] / PESO)),
    }


ORDEM = ["quina", "afundamento", "pose", "normal", "atrito", "movimento", "piso"]


def momento_medido(m):
    """Momento de todas as forças de contato em torno do CM, em pesos × metro.
    Zero = o carro está em equilíbrio também de rotação (só vale travado)."""
    r = CARROS[m["rig"]][0]
    giro = termos_medidos(m)["normal"]["d_angulo"]
    total = 0.0
    for quem in ("sobe", "outro"):
        zc, yc = m[f"{quem}_roda_z"], m[f"{quem}_roda_y"]
        for onde, nz, ny in (("quina", m[f"{quem}_quina_nz"], m[f"{quem}_quina_ny"]), ("piso", 0.0, 1.0)):
            n, t = m[f"{quem}_{onde}_n"], m[f"{quem}_{onde}_t"]
            fz, fy = n * nz + t * ny, n * ny - t * nz
            if quem == "sobe" and onde == "quina":      # o ponto é o geométrico
                ang = math.atan2(-nz, ny) + giro
                nz, ny = -math.sin(ang), math.cos(ang)
            total += (zc - r * nz - m["cm_z"]) * fy - (yc - r * ny - m["cm_y"]) * fz
    return total / PESO


def comparar_uma(m):
    r, L, e = CARROS[m["rig"]]
    base = (m["eixo"], r, L, m["mu"], e)
    termos = termos_medidos(m)
    h0 = altura(*base) * 1000
    linha = {k: m[k] for k in CAMPOS_CASO}
    linha["escapou_no_fim"] = int(m["escapou"])
    linha["banco_mm"] = m["h_mm"] - 1
    linha["conta_mm"] = h0
    acumulado, antes = {}, h0
    for nome in ORDEM:
        acumulado.update(termos[nome])
        agora = altura(*base, **acumulado) * 1000
        linha[f"escada_{nome}"] = agora - antes
        antes = agora
    linha["conta_final_mm"] = antes
    linha["sobra_mm"] = linha["banco_mm"] - antes
    com_quina = altura(*base, **termos["quina"]) * 1000
    for nome in ORDEM[1:]:
        linha[f"sozinho_{nome}"] = altura(*base, **termos["quina"], **termos[nome]) * 1000 - com_quina

    # O empurrão: o que a conta publicada, só com a quina do banco, já supõe na
    # altura em que o banco parou, contra o que o Jolt entregou.
    q = equilibrio(m["h_mm"] / 1000, *base, **termos["quina"])
    linha["empurrao_conta_N"] = q["pode"] * PESO
    linha["empurrao_precisa_N"] = q["t2"] * PESO
    linha["empurrao_medido_N"] = m["outro_quina_t"] + m["outro_piso_t"]
    linha["carga_outro_conta_N"] = q["n2"] * PESO
    linha["carga_outro_medida_N"] = m["outro_quina_n"] + m["outro_piso_n"]
    # Na roda que sobe: P horizontal e W vertical que chegam pelo eixo.
    p, w = m["sobe_junta_z"], -m["sobe_junta_y"] + 2 * MASSA_RODA * G
    linha["P_N"], linha["W_N"] = p, w
    linha["roda_sozinha_mm"] = altura_da_roda(p, w, m["mu"], r, m["quina_mm"] / 1000) * 1000
    # Quantos milímetros valem os newtons que o banco entregou além da conta.
    a_mais = linha["empurrao_medido_N"] - linha["empurrao_conta_N"]
    linha["empurrao_a_mais_mm"] = linha["roda_sozinha_mm"] - 1000 * altura_da_roda(
        p - a_mais, w, m["mu"], r, m["quina_mm"] / 1000)
    linha["sem_empurrao_mm"] = altura_da_roda(0, w, m["mu"], r, m["quina_mm"] / 1000) * 1000
    linha["normal_deitada_graus"] = math.degrees(termos["normal"]["d_angulo"])
    linha["momento_m"] = momento_medido(m)
    linha["res_carro_max_N"] = max(m["res_roda_max"], m["res_chassi_max"], m["res_carro_max"])
    return linha


def comparar():
    linhas = []
    for l in ler("medidas.csv"):
        m = {k: (v if k in ("rig", "situacao", "eixo") else float(v)) for k, v in l.items()}
        if m["situacao"] == "travado":
            linhas.append(comparar_uma(m))
    ordem = {chave(c): i for i, c in enumerate(casos())}
    linhas.sort(key=lambda l: ordem[chave(l)])
    if not linhas:
        sys.exit("medidas.csv vazio: rode `limites` e `medir` antes")
    with open(os.path.join(SAIDA, "termos.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in l.items()} for l in linhas)
    print("rig    mu  quina  vel  mola folga cache | conta |  " + "  ".join(f"{n[:7]:>7}" for n in ORDEM)
          + " | prevê  banco  sobra | empurrão N: medido  conta | roda soz.")
    for l in linhas:
        print(f"{l['rig']} {l['mu']:4.1f} {l['quina_mm']:5.0f} {l['vel']:5.2f} {l['mola_hz']:5.1f} {l['folga_mm']:4.0f} {l['cache']:5.0f}"
              f"  | {l['conta_mm']:5.0f} |  " + "  ".join(f"{l['escada_' + n]:+7.1f}" for n in ORDEM)
              + f" | {l['conta_final_mm']:5.0f}  {l['banco_mm']:5.0f}  {l['sobra_mm']:+5.1f} |"
              f"       {l['empurrao_medido_N']:7.0f} {l['empurrao_conta_N']:7.0f} | {l['roda_sozinha_mm']:5.0f}")


if __name__ == "__main__":
    acoes = {"limites": limites, "duracao": duracao, "medir": medir, "comparar": comparar}
    if len(sys.argv) != 2 or sys.argv[1] not in acoes:
        sys.exit(__doc__)
    acoes[sys.argv[1]]()
