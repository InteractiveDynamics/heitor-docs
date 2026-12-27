#!/usr/bin/env python3
"""Refaz análise, resumo e gráficos a partir de dados/*.csv, sem simular.

    python3 tools/explorador/graficos.py      # de gdjolt/

Escreve gh-pages/src/components/DossieExplorador/{resumo.json,img/*.svg}. A
mesma tabela gera sempre os mesmos arquivos.
"""
import csv
import json
import math
import os
import sys
from html import escape

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import amostragem as am
import analise as an

DADOS = os.path.join(AQUI, "dados")
SAIDA = os.path.join(AQUI, "../../../gh-pages/src/components/DossieExplorador")

# Do site (custom.css); Lua e Terra são os dois acentos dele, um tom abaixo,
# conferidos para daltonismo e contraste sobre a superfície.
TINTA, MEIA, FRACA, GRADE, FUNDO = "#efe9dc", "#bdb5a5", "#a0988a", "#332f28", "#211e1a"
COR = {"lua": "#c98f2a", "terra": "#4f94d4"}
APAGADO = "#6b6458"
NOME = {"raio": "Raio da roda", "largura": "Largura da roda", "massa": "Massa", "entre_eixos": "Entre-eixos",
        "cm": "Altura do centro de massa", "torque": "Torque por roda"}
UNIDADE = {"raio": "m", "largura": "m", "massa": "kg", "entre_eixos": "m", "cm": "m acima dos eixos", "torque": "N·m"}
CORPO = {"lua": "Lua", "terra": "Terra"}


def num(v, casas=2):
    """Número com vírgula e sem zeros à direita."""
    t = f"{v:.{casas}f}"
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return ("0" if t == "-0" else t).replace(".", ",").replace("-", "−")


class Svg:
    def __init__(self, w, h, titulo, desc):
        self.w, self.h, self.p = w, h, []
        self.cab = f"<title>{escape(titulo)}</title><desc>{escape(desc)}</desc>"

    def add(self, s):
        self.p.append(s)

    def linha(self, x1, y1, x2, y2, cor=GRADE, w=1, extra=""):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{cor}" stroke-width="{w}" {extra}/>')

    def texto(self, x, y, t, cor=MEIA, tam=13, ancora="start", peso=400):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" fill="{cor}" font-size="{tam}" text-anchor="{ancora}" font-weight="{peso}">{escape(t)}</text>')

    def ponto(self, x, y, r, cor, dica="", opac=1.0):
        t = f"<title>{escape(dica)}</title>" if dica else ""
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{cor}" fill-opacity="{opac}" stroke="{FUNDO}" stroke-width="1.5">{t}</circle>')

    def losango(self, x, y, r, dica=""):
        self.add(f'<path d="M{x:.1f} {y - r:.1f}L{x + r:.1f} {y:.1f}L{x:.1f} {y + r:.1f}L{x - r:.1f} {y:.1f}Z" fill="{TINTA}" '
                 f'stroke="{FUNDO}" stroke-width="1.5"><title>{escape(dica)}</title></path>')

    def gravar(self, nome):
        os.makedirs(os.path.join(SAIDA, "img"), exist_ok=True)
        with open(os.path.join(SAIDA, "img", nome), "w", encoding="utf-8") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" role="img" '
                    f'font-family="\'IBM Plex Sans\', system-ui, sans-serif">{self.cab}\n' + "\n".join(self.p) + "\n</svg>\n")


class Eixos:
    """Quadro com escala linear ou log em x e linear em y."""

    def __init__(self, svg, x, y, w, h, fx, fy, log=False):
        self.s, self.x, self.y, self.w, self.h, self.fx, self.fy, self.log = svg, x, y, w, h, fx, fy, log

    def px(self, v):
        a, b = self.fx
        u = math.log(v / a) / math.log(b / a) if self.log else (v - a) / (b - a)
        return self.x + u * self.w

    def py(self, v):
        """Rampa −1 (não anda) desce para −2,5: longe do zero o bastante para ler."""
        a, b = self.fy
        v = -2.5 if v == -1 else v
        return self.y + self.h - (v - a) / (b - a) * self.h

    def desenhar(self, tx, ty, nome_x="", nome_y="", rotulo_y=True, casas=2):
        for v in ty:
            self.s.linha(self.x, self.py(v), self.x + self.w, self.py(v))
            if rotulo_y:
                self.s.texto(self.x - 8, self.py(v) + 4, num(v), FRACA, 12, "end")
        if rotulo_y and self.fy[0] < -2.5:
            self.s.texto(self.x - 8, self.py(-1) + 4, "não anda", FRACA, 12, "end")
        for v in tx:
            self.s.texto(self.px(v), self.y + self.h + 18, num(v, casas), FRACA, 12, "middle")
        if nome_x:
            self.s.texto(self.x + self.w / 2, self.y + self.h + 38, nome_x, MEIA, 13, "middle")
        if nome_y:
            self.s.texto(self.x - 64, self.y - 14, nome_y, MEIA, 13)


def legenda(s, x, y, itens):
    for cor, forma, t in itens:
        if forma == "losango":
            s.losango(x + 5, y - 4, 6)
        else:
            s.ponto(x + 5, y - 4, 5, cor)
        s.texto(x + 16, y, t, MEIA, 13)
        x += 32 + 7.1 * len(t)


def dica(l):
    r = lambda v: "não anda" if v < 0 else f"{num(v)}°"
    return (f"{l['id']}: raio {num(100 * l['raio'], 1)} cm, largura {num(100 * l['largura'], 1)} cm, {num(l['massa'], 1)} kg, "
            f"entre-eixos {num(l['entre_eixos'])} m, torque {num(l['torque'])} N·m → rampa Lua {r(l['rampa_lua'])}, "
            f"Terra {r(l['rampa_terra'])}; degrau Lua {num(l['degrau_lua'])} cm, Terra {num(l['degrau_terra'])} cm")


SAIDAS = [("rampa_lua", "Rampa na Lua"), ("rampa_terra", "Rampa na Terra"), ("degrau_lua", "Degrau na Lua"), ("degrau_terra", "Degrau na Terra")]


def g_sensibilidade(sens, nome="sensibilidade.svg", titulo="Sensibilidade de cada parâmetro"):
    s = Svg(900, 520, titulo,
            "Correlação parcial de postos, de −1 a +1, de cada parâmetro com a rampa e o degrau máximos na Lua e na Terra.")
    for i, (k, rotulo) in enumerate(SAIDAS):
        x0, y0 = 190 + (i % 2) * 360, 42 + (i // 2) * 250
        e = Eixos(s, x0, y0, 320, 170, (-1, 1), (0, 1))
        s.texto(x0, y0 - 16, rotulo + (f" ({sens[k]['n']} projetos)" if "n" in sens[k] else ""), TINTA, 15, peso=600)
        for v in (-1, -0.5, 0, 0.5, 1):
            s.linha(e.px(v), y0, e.px(v), y0 + 170, FRACA if v == 0 else GRADE)
            s.texto(e.px(v), y0 + 188, num(v, 1), FRACA, 12, "middle")
        for j, p in enumerate(an.PARAMS):
            y = y0 + 16 + j * 28
            v, lo, hi = sens[k][p]
            if i % 2 == 0:
                s.texto(x0 - 14, y + 4, NOME[p], MEIA, 13, "end")
            cor = COR[k.split("_")[1]]
            s.linha(e.px(lo), y, e.px(hi), y, cor, 2, 'stroke-linecap="round"')
            s.ponto(e.px(v), y, 5.5, cor, f"{NOME[p]}: {num(v)} (95 %: {num(lo)} a {num(hi)})")
    s.texto(190, 510, "← mais do parâmetro, menos capacidade      ·      mais do parâmetro, mais capacidade →", FRACA, 13)
    s.gravar(nome)


def g_frente(nome, bons, frente, ganho, unidade, titulo, topo, passo):
    ids = {l["id"] for l in frente}
    s = Svg(900, 440, titulo, "Cada ponto é um projeto. À esquerda contra a massa, à direita contra o torque por roda. "
            "Em destaque, os projetos que nenhum outro supera ao mesmo tempo em capacidade, massa e torque.")
    base = -3.6 if ganho.startswith("rampa") else -0.8
    paineis = (("massa", (8, 52), (10, 20, 30, 40, 50), False, "Massa do rover (kg)", 72),
               ("torque", (0.09, 22), (0.1, 0.3, 1, 3, 10, 20), True, "Torque por roda (N·m, escala log)", 516))
    for p, fx, tx, log, rot, x0 in paineis:
        e = Eixos(s, x0, 70, 356, 300, fx, (base, topo), log)
        e.desenhar(tx, range(0, int(topo) + 1, passo), rot, unidade if p == "massa" else "", True, 1)
        for l in sorted(bons, key=lambda l: (l["id"] in ids, l["id"])):
            if l["id"] == "pragyan":
                continue
            dentro = l["id"] in ids
            s.ponto(e.px(l[p]), e.py(l[ganho]), 5.5 if dentro else 4, COR["lua"] if dentro else APAGADO, dica(l), 1 if dentro else 0.75)
        for l in bons:
            if l["id"] == "pragyan":
                s.losango(e.px(l[p]), e.py(l[ganho]), 7, dica(l))
    legenda(s, 60, 24, [(COR["lua"], "ponto", f"na frente de Pareto ({len(ids - {'pragyan'})})"), (APAGADO, "ponto", "superado por outro"), ("", "losango", "Pragyan")])
    s.gravar(nome)


def g_dispersao(bons):
    s = Svg(900, 600, "Rampa máxima contra cada parâmetro", "Seis quadros, um por parâmetro, com a rampa máxima largado parado na Lua e na Terra.")
    ticks = {"raio": (0.05, 0.1, 0.15), "largura": (0.05, 0.1, 0.15), "massa": (10, 30, 50), "entre_eixos": (0.5, 0.75, 1),
             "cm": (0.05, 0.15, 0.25), "torque": (0.1, 1, 10)}
    topo = 5 * math.ceil((max(max(l["rampa_lua"], l["rampa_terra"]) for l in bons) + 1) / 5)
    for i, p in enumerate(an.PARAMS):
        a, b, esc = am.FAIXAS[p]
        log = esc == "log"
        f = (a / 1.15, b * 1.15) if log else (a - 0.04 * (b - a), b + 0.04 * (b - a))
        e = Eixos(s, 72 + (i % 3) * 282, 80 + (i // 3) * 270, 250, 190, f, (-3.6, topo), log)
        e.desenhar(ticks[p], range(0, topo + 1, 10 if topo > 25 else 5), f"{NOME[p]} ({UNIDADE[p]})", "Rampa máxima (°)" if i % 3 == 0 else "", i % 3 == 0)
        for c in ("terra", "lua"):
            for l in bons:
                s.ponto(e.px(l[p]), e.py(l[f"rampa_{c}"]), 3.5, COR[c], dica(l), 0.8)
    legenda(s, 50, 24, [(COR["lua"], "ponto", "Lua"), (COR["terra"], "ponto", "Terra"), ])
    s.gravar("dispersao.svg")


def torque_por_peso(l, c):
    """Torque de uma roda dividido por (peso da roda × raio): sem unidade."""
    return l["torque"] / (l["massa"] * {"lua": 1.62, "terra": 9.81}[c] / 6 * l["raio"])


def g_torque(bons, joelho):
    s = Svg(900, 430, "Rampa máxima contra o torque relativo ao peso",
            "Torque por roda dividido por peso por roda vezes raio, em escala log. Lua e Terra na mesma curva: abaixo do joelho o motor limita, acima o solo limita.")
    xs = [torque_por_peso(l, c) for l in bons for c in an.CORPOS]
    topo = 5 * math.ceil((max(l["rampa_lua"] for l in bons) + 1) / 5)
    e = Eixos(s, 72, 70, 800, 290, (min(xs) / 1.2, max(xs) * 1.2), (-3.6, topo), True)
    e.desenhar([v for v in (0.03, 0.1, 0.3, 1, 3, 10, 30, 100) if min(xs) / 1.2 <= v <= max(xs) * 1.2], range(0, topo + 1, 5),
               "Torque por roda ÷ (peso por roda × raio), sem unidade, escala log", "Rampa máxima (°)")
    s.linha(e.px(joelho), 70, e.px(joelho), 360, MEIA, 1.5, 'stroke-dasharray="6 4"')
    s.texto(e.px(joelho) + 8, 350, f"{num(joelho)}: daqui para a direita o motor não limita mais", MEIA, 13)
    for c in ("terra", "lua"):
        for l in bons:
            s.ponto(e.px(torque_por_peso(l, c)), e.py(l[f"rampa_{c}"]), 4, COR[c], dica(l), 0.85)
    legenda(s, 60, 24, [(COR["lua"], "ponto", "Lua"), (COR["terra"], "ponto", "Terra")])
    s.gravar("torque.svg")


def g_solo(solo):
    linhas = [r for r in solo if r["id"] == "pragyan"]
    ordem = list(dict.fromkeys(r["solo"] for r in linhas))
    rot = {"B": "B (o usado)", "c=0": "só c = 0", "c=350": "só c = 350 Pa", "phi=31": "só φ = 31°", "phi=39": "só φ = 39°",
           "K=0.0102": "só K = 1,02 cm", "K=0.0254": "só K = 2,54 cm", "kc=0": "só k_c = 0", "kc=2800": "só k_c = 2,8 kN/m²"}
    alt = 64 + 28 * len(ordem) + 50
    s = Svg(900, alt, "Rampa máxima do Pragyan em cada solo", "Os cinco solos do projeto do LRV e cada parâmetro mudado sozinho a partir do solo B.")
    e = Eixos(s, 190, 56, 660, 28 * len(ordem), (0, 30), (0, 1))
    for v in range(0, 31, 5):
        s.linha(e.px(v), 56, e.px(v), 56 + 28 * len(ordem))
        s.texto(e.px(v), 56 + 28 * len(ordem) + 18, num(v), FRACA, 12, "middle")
    s.texto(520, 56 + 28 * len(ordem) + 40, "Rampa máxima, largado parado (°)", MEIA, 13, "middle")
    for i, nome in enumerate(ordem):
        y = 70 + 28 * i
        s.texto(176, y + 4, rot.get(nome, nome), MEIA, 13, "end")
        v = {r["corpo"]: r["rampa"] for r in linhas if r["solo"] == nome}
        if len(v) == 2:
            s.linha(e.px(v["lua"]), y, e.px(v["terra"]), y, GRADE, 2)
        for c in ("terra", "lua"):
            if c in v:
                s.ponto(e.px(max(v[c], 0)), y, 5.5, COR[c], f"{CORPO[c]}, {rot.get(nome, 'solo ' + nome)}: {num(v[c])}°")
    legenda(s, 190, 24, [(COR["lua"], "ponto", "Lua"), (COR["terra"], "ponto", "Terra")])
    s.gravar("solo.svg")


def ler(nome):
    try:
        with open(os.path.join(DADOS, nome), newline="", encoding="utf-8") as f:
            return an.numerico(list(csv.DictReader(f)))
    except FileNotFoundError:
        return []


def mediana(v):
    v = sorted(v)
    n = len(v)
    return (v[n // 2] + v[(n - 1) // 2]) / 2 if n else None


def achar_joelho(bons):
    """Torque relativo a partir do qual ele deixa de explicar a rampa: a menor
    fronteira, em passos de 5 %, em que |correlação de postos| < 0,1 acima dela.
    Cada corpo entra com a rampa menos a mediana do corpo."""
    pares = []
    for c in an.CORPOS:
        for l in bons:
            pares.append((torque_por_peso(l, c), l, c))
    x = min(p[0] for p in pares)
    while True:
        rs = []
        for c in an.CORPOS:
            sub = [(t, l) for t, l, k in pares if k == c and t >= x]
            if len(sub) < 40:
                return None
            r = an.prcc([[l[p] for _, l in sub] for p in an.PARAMS if p != "torque"] + [[t for t, _ in sub]], [l[f"rampa_{c}"] for _, l in sub])
            rs.append(abs(r[-1]))
        if max(rs) < 0.1:
            return x
        x *= 1.05


def com_motor_de_sobra(bons, corte=1.0):
    """Sensibilidade só entre quem tem torque relativo ≥ corte: o que importa
    quando o motor já não é o limite. {saída: {"n": …, parâmetro: (v, lo, hi)}}"""
    out = {}
    for k, _ in SAIDAS:
        sub = [l for l in bons if torque_por_peso(l, k.split("_")[1]) >= corte]
        out[k] = {"n": len(sub)}
        if len(sub) >= 30:
            out[k].update({p: [round(x, 3) for x in v] for p, v in an.prcc_com_intervalo(sub, k).items()})
    return out


def resumo_projeto(l):
    campos = [*an.PARAMS, "rampa_lua", "rampa_terra", "degrau_lua", "degrau_terra"]
    return {"id": l["id"], **{k: l[k] for k in campos}}


def main():
    linhas = ler("projetos.csv")
    bons, fora = an.validos(linhas)
    amostra = [l for l in bons if l["id"] != "pragyan"]
    pragyan = next(l for l in linhas if l["id"] == "pragyan")
    sens = {k: an.prcc_com_intervalo(amostra, k) for k, _ in SAIDAS}
    frentes = {k: an.frente(amostra, k) for k, _ in SAIDAS}

    def firmes(k):
        """Ficam na frente mesmo com 1° ou 1 cm a menos: diferença maior que o erro."""
        return [l["id"] for l in frentes[k]
                if any(f["id"] == l["id"] for f in an.frente([dict(o, **{k: o[k] - (o["id"] == l["id"])}) for o in amostra], k))]

    joelho = achar_joelho(amostra)
    sobra = com_motor_de_sobra(amostra)
    conv, mono, solo = ler("convergencia.csv"), ler("monotonia.csv"), ler("solo.csv")
    resumo_conv = {}
    for m in dict.fromkeys(r["mudanca"] for r in conv):
        rs = [r for r in conv if r["mudanca"] == m and not r["falha"]]
        resumo_conv[m] = {"projetos": len(rs), "falhas": sum(1 for r in conv if r["mudanca"] == m and r["falha"])}
        for k, _ in SAIDAS:
            d = [r[k] - r[f"{k}_base"] for r in rs]
            # Quem não tem a capacidade dá mudança 0 sem provar nada: conta à parte.
            tem = sum(max(r[k], r[f"{k}_base"]) >= an.MINIMO[k] for r in rs)
            resumo_conv[m][k] = {"com_capacidade": tem, "min": min(d), "max": max(d), "ate_1": sum(abs(x) <= 1 for x in d), "media": round(sum(d) / len(d), 2)}
    domina = [resumo_projeto(l) for l in an.melhores_que(amostra, pragyan)]
    resumo = {
        "medidos": len(linhas) - 1,
        "validos": len(amostra),
        "descartados": {m: len([i for i in v if i != "pragyan"]) for m, v in sorted(fora.items())},
        "pragyan": {**resumo_projeto(pragyan), "valido": pragyan in bons},
        "sensibilidade": {k: {p: [round(x, 3) for x in v] for p, v in s.items()} for k, s in sens.items()},
        "sensibilidade_motor_de_sobra": sobra,
        "frentes": {k: [resumo_projeto(l) for l in f] for k, f in frentes.items()},
        "firmes": {k: firmes(k) for k in frentes},
        "melhores_que_pragyan": domina,
        "joelho_torque": round(joelho, 2) if joelho else None,
        "distribuicao": {k: {"min": min(l[k] for l in amostra), "mediana": mediana([l[k] for l in amostra]), "max": max(l[k] for l in amostra)}
                         for k, _ in SAIDAS},
        "no_teto_rampa": sum(l["rampa_lua"] >= 35 for l in amostra),
        "nao_anda": {c: sum(l[f"rampa_{c}"] < 0 for l in amostra) for c in an.CORPOS},
        "tombaram": {k: int(sum(l[f"tombou_{k}"] or 0 for l in amostra)) for k, _ in SAIDAS},
        "torque_no_limite": {c: {"mediana": mediana([l[f"torque_limite_{c}"] for l in amostra if l[f"torque_limite_{c}"] != ""]),
                                 "max": max(l[f"torque_limite_{c}"] for l in amostra if l[f"torque_limite_{c}"] != "")} for c in an.CORPOS},
        "degrau_em_raios": {c: {str(q): round(v, 2) for q, v in (
            ("mediana", mediana([l[f"degrau_{c}"] / 100 / l["raio"] for l in amostra])),
            ("max", max(l[f"degrau_{c}"] / 100 / l["raio"] for l in amostra)))} for c in an.CORPOS},
        "convergencia": resumo_conv,
        "monotonia": {"casos": len(mono), "contradizem": int(sum(r["contradiz"] for r in mono)),
                      "quais": [f"{r['id']} {r['tipo']} {r['corpo']} {num(r['valor'])} (limite {num(r['limite_busca'])})" for r in mono if r["contradiz"]]},
        "solo": solo,
    }
    os.makedirs(SAIDA, exist_ok=True)
    g_sensibilidade(sens)
    if all("raio" in v for v in sobra.values()):
        g_sensibilidade(sobra, "sensibilidade-motor-de-sobra.svg", "Sensibilidade só entre projetos com motor de sobra")
    teto = lambda k, p: p * math.ceil((max(l[k] for l in bons) + 1) / p)
    g_frente("frente-rampa.svg", bons, frentes["rampa_lua"], "rampa_lua", "Rampa máxima na Lua (°)", "Rampa na Lua contra massa e torque", teto("rampa_lua", 5), 5)
    g_frente("frente-degrau.svg", bons, frentes["degrau_lua"], "degrau_lua", "Degrau máximo na Lua (cm)", "Degrau na Lua contra massa e torque", teto("degrau_lua", 5), 5)
    g_dispersao(amostra)
    if joelho:
        g_torque(amostra, joelho)
    if solo:
        g_solo(solo)
    with open(os.path.join(SAIDA, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{len(amostra)} projetos válidos de {len(linhas) - 1}; frentes: " + ", ".join(f"{k} {len(f)}" for k, f in frentes.items()))


if __name__ == "__main__":
    main()
