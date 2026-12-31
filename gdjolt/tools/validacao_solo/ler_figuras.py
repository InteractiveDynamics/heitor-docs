#!/usr/bin/env python3
"""Lê os pontos das figuras dos três artigos e grava dados/ensaios.csv. De gdjolt/:

    python3 tools/validacao_solo/ler_figuras.py PASTA_DOS_PDFS [--conferir PASTA]

Só é preciso para refazer a leitura: refazer.py usa o CSV já gravado. Pede
pymupdf, e os PDFs com os nomes de dados/fontes.json (confere o sha256).
Yoshida e Inotsume têm figura vetorial: leio as coordenadas do desenho. A do MER
é imagem: as posições em pixel estão em MER_PX, achadas pelo centro das manchas.
--conferir grava PNGs com os pontos lidos por cima da figura original.
"""
import argparse
import csv
import hashlib
import json
import os
import statistics as st

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(AQUI, "dados")
CAMPOS = ["fonte", "carga_N", "grandeza", "patinacao", "valor", "leitura", "desvio", "n", "figura", "pagina_pdf"]


def eixo(p0, v0, p1, v1):
    """Função posição → valor, de duas marcas do eixo."""
    return lambda p: v0 + (p - p0) * (v1 - v0) / (p1 - p0)


# ---- MER (Zhou 2014, Fig. 10): imagem de 926 × 2366 px, 300 dpi ----------------
# Por grandeza: eixo x, eixo y, e (patinação, centro y, ponta da barra) por carga.
# Ponta None: a barra se confunde com as marcas do eixo ou com a outra série.
MER_X = {"afundamento": (103.5, 789.0), "torque": (102.5, 780.5), "tracao": (103.5, 786.0)}
MER_Y = {"afundamento": (669.5, 0, 53.5, 40), "torque": (1486.5, 0, 877.5, 12), "tracao": (2287.5, 0, 1674.5, 50)}
MER_PX = {
    ("afundamento", 100): [(0, 462.0, None), (.1, 503.0, 561.5), (.2, 458.5, 503.0), (.4, 375.0, 329.5), (.6, 251.5, 315.0)],
    ("afundamento", 135): [(0, 497.0, None), (.1, 430.5, 387.5), (.2, 407.5, 367.5), (.4, 287.0, 258.0), (.6, 150.0, 107.0)],
    ("torque", 100): [(0, 1380.0, None), (.1, 1243.0, None), (.2, 1192.5, None), (.4, 1147.0, None), (.6, 1111.0, None)],
    ("torque", 135): [(0, 1340.5, None), (.1, 1176.5, None), (.2, 1095.5, None), (.4, 1035.5, None), (.6, 999.5, None)],
    ("tracao", 100): [(0, 2218.5, 2240.5), (.1, 2003.5, 2022.5), (.2, 1923.5, 1899.5), (.4, 1916.5, 1955.5), (.6, 1868.5, 1883.5)],
    ("tracao", 135): [(0, 2188.0, 2155.5), (.1, 1955.0, 1935.5), (.2, 1884.0, 1847.5), (.4, 1799.0, 1777.5), (.6, 1798.5, 1833.5)],
}
MER_ERRO_PX = 2.0


def mer():
    linhas = []
    for (g, carga), pontos in MER_PX.items():
        a, va, b, vb = MER_Y[g]
        y, escala = eixo(a, va, b, vb), abs((vb - va) / (b - a))
        for s, py, ponta in pontos:
            linhas.append(["mer", carga, g, s, y(py), MER_ERRO_PX * escala, "" if ponta is None else abs(y(ponta) - y(py)), 10,
                           "Fig. 10" + {"afundamento": "A", "torque": "B", "tracao": "C"}[g], 13])
    return linhas


# ---- Andy 2 (Inotsume 2016, Fig. 2.8): vetorial ---------------------------------

def andy(pagina):
    """Pontos de β = 0 (preto) e a curva tracejada: o modelo do autor, sem ajuste."""
    linhas, curvas = [], {}
    paineis = {"tracao": (eixo(231.53, 0, 405.43, 1), eixo(214.62, -10, 78.54, 50), (78, 215), 60 / 136.08),
               "afundamento": (eixo(227.06, 0, 405.33, 1), eixo(580.78, 0, 441.28, 60), (441, 581), 60 / 139.5)}
    for d in pagina.get_drawings():
        r = d["rect"]
        if d["type"] != "s" or sum(d["color"]) > 0:
            continue
        for g, (fx, fy, (y0, y1), escala) in paineis.items():
            if not (y0 <= r.y0 and r.y1 <= y1):
                continue
            if len(d["items"]) >= 60 and d["dashes"] != "[] 0":
                pts = [d["items"][0][1]] + [i[2] for i in d["items"]]
                curvas[g] = [(fx(p.x), fy(p.y)) for p in pts]
            elif len(d["items"]) == 1 and r.width < 0.01 and 2 < r.height < 30:
                linhas.append(["andy2", 66.2, g, round(fx(r.x0), 3), fy((r.y0 + r.y1) / 2), 0.15 * escala,
                               abs(fy(r.y0) - fy(r.y1)) / 2, 2, "Fig. 2.8" + ("a" if g == "tracao" else "c"), 32])
    return linhas, curvas


# ---- Yoshida 2003 (Figs. 4, 5 e 6): vetorial --------------------------------------

def centros(desenhos):
    """Centro de cada cruz: dois traços que se cortam no meio."""
    pts = [((i[1].x + i[2].x) / 2, (i[1].y + i[2].y) / 2) for d in desenhos for i in d["items"]]
    assert len(pts) % 2 == 0
    out = []
    for a, b in zip(pts[::2], pts[1::2]):
        assert abs(a[0] - b[0]) < 0.3 and abs(a[1] - b[1]) < 0.3, (a, b)
        out.append(a)
    return out


def yoshida(pagina, largura_faixa=0.1):
    d = pagina.get_drawings()
    cor = lambda x: tuple(round(v, 1) for v in x["color"] or ())
    linhas = []
    # Fig. 6: nuvem de cruzes. Uma linha por faixa de patinação: mediana e desvio.
    fx, fy = eixo(347.2, 0, 482.8, .8), eixo(599.9, 0, 523.3, 15)
    for carga, c in ((24.5, (0.0, 0.8, 0.0)), (34.3, (0.0, 1.0, 1.0))):
        nuvem = [(fx(x), fy(y)) for x, y in centros([k for k in d[73:86] if cor(k) == c])]
        for i in range(10):
            f = [p for p in nuvem if i * largura_faixa <= p[0] < (i + 1) * largura_faixa]
            if len(f) >= 3:
                linhas.append(["yoshida", carga, "tracao", round(st.median(p[0] for p in f), 3), st.median(p[1] for p in f),
                               0.1, st.stdev(p[1] for p in f), len(f), "Fig. 6", 4])
    # Fig. 5: afundamento no tempo; média depois de 15 s. O artigo não diz a carga.
    ft, fh = eixo(363.5, 0, 467.6, 20), eixo(290.8, 0, 379.1, 25)
    for s, ids in ((.561, range(48, 52)), (.763, range(44, 48))):
        z = [fh(i[2].y) for k in ids for i in d[k]["items"] if ft(i[2].x) > 15]
        linhas.append(["yoshida", "", "afundamento", s, st.mean(z), 0.2, st.stdev(z), len(z), "Fig. 5", 4])
    # Fig. 4: placa. Quadrados medidos, em pressão (Pa) e afundamento (mm).
    # As marcas de cima vão de 500 em 500 Pa; as rotuladas são 1000 (x = 403,3) e 2000 (444,9).
    fp, fz = eixo(403.3, 1000, 444.9, 2000), eixo(98.4, .5, 166.8, 3.0)
    placa = []
    for b, k in ((116, 18), (60, 19)):
        for i in d[k]["items"]:
            placa.append([b, round(fz((i[1].y + i[2].y) / 2), 4), round(fp((i[1].x + i[2].x) / 2), 1)])
    return linhas, placa


def gravar(nome, campos, linhas):
    with open(os.path.join(DADOS, nome), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(campos)
        w.writerows([[f"{v:.4g}" if isinstance(v, float) else v for v in l] for l in linhas])


def conferir(pasta, docs, linhas, placa):
    """Desenha os pontos lidos por cima das figuras."""
    import pymupdf
    vermelho = (1, 0, 0.6)
    for fonte, num, recorte, zoom in (("yoshida", 3, (315, 60, 535, 625), 3), ("andy2", 31, (195, 70, 415, 610), 3)):
        pg = docs[fonte][num]
        inv = {("yoshida", "tracao"): (eixo(0, 347.2, .8, 482.8), eixo(0, 599.9, 15, 523.3)),
               ("yoshida", "placa"): (eixo(1000, 403.3, 2000, 444.9), eixo(.5, 98.4, 3.0, 166.8)),
               ("andy2", "tracao"): (eixo(0, 231.53, 1, 405.43), eixo(-10, 214.62, 50, 78.54)),
               ("andy2", "afundamento"): (eixo(0, 227.06, 1, 405.33), eixo(0, 580.78, 60, 441.28))}
        pts = [(l[2], l[3], l[4]) for l in linhas if l[0] == fonte]
        if fonte == "yoshida":
            pts += [("placa", p, z) for _, z, p in placa]
        for g, x, y in pts:
            if (fonte, g) in inv:
                fx, fy = inv[fonte, g]
                pg.draw_circle((fx(x), fy(y)), 3, color=vermelho, width=0.6)
        pg.get_pixmap(clip=pymupdf.Rect(*recorte), matrix=pymupdf.Matrix(zoom, zoom)).save(os.path.join(pasta, fonte + ".png"))
    from PIL import Image, ImageDraw
    doc = docs["mer"]
    xref = next(i[0] for i in doc[12].get_images() if i[2] == 926)
    pix = pymupdf.Pixmap(doc, xref)
    im = Image.frombytes("L" if pix.n == 1 else "RGB", (pix.width, pix.height), pix.samples).convert("RGB")
    dr = ImageDraw.Draw(im)
    for (g, _), pontos in MER_PX.items():
        x0, x6 = MER_X[g]
        for s, py, ponta in pontos:
            x = x0 + s / .6 * (x6 - x0)
            dr.ellipse((x - 17, py - 17, x + 17, py + 17), outline=(255, 0, 150), width=3)
            if ponta:
                dr.line((x - 20, ponta, x + 20, ponta), fill=(255, 0, 150), width=2)
    im.save(os.path.join(pasta, "mer.png"))


def main():
    import pymupdf
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs")
    ap.add_argument("--conferir")
    a = ap.parse_args()
    with open(os.path.join(DADOS, "fontes.json"), encoding="utf-8") as f:
        fontes = json.load(f)["fontes"]
    docs = {}
    for nome, f in fontes.items():
        caminho = os.path.join(a.pdfs, f["pdf"])
        with open(caminho, "rb") as arq:
            if hashlib.sha256(arq.read()).hexdigest() != f["sha256"]:
                raise SystemExit(f"{caminho}: não é o PDF que li (sha256 diferente)")
        docs[nome] = pymupdf.open(caminho)
    yo, placa = yoshida(docs["yoshida"][3])
    an, curvas = andy(docs["andy2"][31])
    linhas = sorted(yo + an + mer(), key=lambda l: (l[0], l[2], str(l[1]), l[3]))
    gravar("ensaios.csv", CAMPOS, linhas)
    gravar("placa_yoshida.csv", ["largura_mm", "afundamento_mm", "pressao_Pa"], placa)
    gravar("curva_autor_andy2.csv", ["grandeza", "patinacao", "valor"], [[g, *p] for g in sorted(curvas) for p in curvas[g]])
    print(len(linhas), "pontos em ensaios.csv;", len(placa), "na placa;", sum(map(len, curvas.values())), "na curva do autor")
    if a.conferir:
        conferir(a.conferir, docs, linhas, placa)


if __name__ == "__main__":
    main()
