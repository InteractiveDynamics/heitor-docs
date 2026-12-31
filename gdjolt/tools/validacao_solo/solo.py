"""Conversões de solo e a conta de papel da roda única (a integral que o banco soma).

Tudo em SI. A conta serve para duas coisas: conferir o banco sem depender dele e
fazer o ajuste, que pede milhares de casos. Quem dá os números da comparação é o
rover_probe.
"""
import math

import numpy as np

ELASTICO = 1.0e7  # Pa/m, SoilParams::elastic em lunar_soil.h
G = 9.81
N = 250


def kphi_de_reece(k_sigma, b, n):
    """p = kσ·(z/b)^n é o Bekker com k_c = 0 e k_φ = kσ/b^n."""
    return k_sigma / b ** n


def k_sigma_reece(c, k_c, rho, b, k_phi, g=G):
    """kσ = c·k_c + ρ·g·b·k_φ, com k_c e k_φ sem dimensão (Wong e Reece)."""
    return c * k_c + rho * g * b * k_phi


def para_bekker(solo, b):
    """Parâmetros do artigo → os do lunar_soil.h, para uma roda de largura b."""
    forma = solo["forma"]
    if forma == "bekker":
        kc, kphi = solo["k_c"], solo["k_phi"]
    elif forma == "reece":
        kc, kphi = 0.0, kphi_de_reece(solo["k_sigma"], b, solo["n"])
    elif forma == "reece_c_gamma":
        ks = k_sigma_reece(solo["c"], solo["k_c"], solo["rho"], b, solo["k_phi"])
        kc, kphi = 0.0, kphi_de_reece(ks, b, solo["n"])
    else:
        raise ValueError(forma)
    return {"n": solo["n"], "k_c": kc, "k_phi": kphi, "c": solo["c"], "phi": solo["phi"], "K": solo["K"]}


def ajustar_placa(pontos, b):
    """n comum e rigidez de cada placa, por mínimos quadrados em log; devolve
    (n, k na largura b), com k = k_c/b + k_φ tirado das duas placas.
    `pontos`: (largura m, afundamento m, pressão Pa)."""
    larguras = sorted({p[0] for p in pontos})
    assert len(larguras) == 2
    A = np.array([[math.log(z)] + [float(l == w) for w in larguras] for l, z, _ in pontos])
    n, *lk = np.linalg.lstsq(A, np.log([p for _, _, p in pontos]), rcond=None)[0]
    k1, k2 = np.exp(lk)
    kc = (k1 - k2) / (1 / larguras[0] - 1 / larguras[1])
    return float(n), float(kc / b + (k1 - kc / larguras[0]))


# ---- integral ---------------------------------------------------------------

def forcas(z, s, r, b, solo, elastico=ELASTICO, tm=None, tr=None, menor=False, mk=1.0):
    """(carga, tração, torque) com o centro imposto. z e s: vetores.

    Sem tm nem tr é o lunar_soil.h: pressão máxima embaixo e, atrás, só o retorno
    elástico. Com tm = (a1, a2) e tr é Wong e Reece: o pico vai para (a1 + a2·s)·θf
    e o contato termina em tr·θf. `menor`: a rigidez usa o menor lado do contato.
    `mk` multiplica a rigidez; ele e solo["K"] podem ser um valor por ponto."""
    z, s = np.atleast_1d(z).astype(float), np.atleast_1d(s).astype(float)
    tf = np.arccos(1 - z / r)
    k = np.broadcast_to(np.asarray(mk * (solo["k_c"] / b + solo["k_phi"]), float), s.shape)
    n, tan = solo["n"], math.tan(math.radians(solo["phi"]))
    u = (np.arange(N) + 0.5) / N
    if tm is None:
        plast = np.maximum(z - k * z ** n / elastico, 0)
        t2 = -np.arccos(1 - plast / r)
        th = t2[:, None] + (tf - t2)[:, None] * u
        sink = np.maximum(r * (np.cos(th) - np.cos(tf)[:, None]), 0)
        cede = k[:, None] * sink ** n
        sg = np.where(th >= 0, cede, np.minimum(cede, np.maximum(elastico * (sink - plast[:, None]), 0)))
    else:
        t2, pico = tr * tf, (tm[0] + tm[1] * s) * tf
        th = t2[:, None] + (tf - t2)[:, None] * u
        P, T2, TF = pico[:, None], t2[:, None], tf[:, None]
        e = np.where(th >= P, th, TF - (th - T2) * (TF - P) / np.maximum(P - T2, 1e-9))
        kk = k[:, None]
        if menor:  # k vale para a largura b; troca b pelo comprimento do contato
            kk = (k * (b / np.minimum(b, r * (np.sin(tf) - np.sin(t2)))) ** n)[:, None]
        sg = kk * np.maximum(r * (np.cos(e) - np.cos(TF)), 0) ** n
    TF, S = tf[:, None], s[:, None]
    j = r * ((TF - th) - (1 - S) * (np.sin(TF) - np.sin(th)))
    K = np.broadcast_to(np.asarray(solo["K"], float), s.shape)[:, None]
    ta = np.where(sg > 0, (solo["c"] + sg * tan) * (1 - np.exp(-np.maximum(j, 0) / K)), 0)
    dA = b * r * (tf - t2) / N
    return (dA * (sg * np.cos(th) + ta * np.sin(th)).sum(1), dA * (ta * np.cos(th) - sg * np.sin(th)).sum(1), dA * r * ta.sum(1))


def equilibrio(carga, s, r, b, solo, **op):
    """(afundamento m, tração N, torque N·m) que seguram a carga. Vetores."""
    s = np.atleast_1d(s).astype(float)
    lo, hi = np.full(s.shape, 1e-6), np.full(s.shape, 0.9 * r)
    for _ in range(27):  # 0,9·r / 2^27: menos de 2 nm
        m = (lo + hi) / 2
        baixo = forcas(m, s, r, b, solo, **op)[0] < carga
        lo, hi = np.where(baixo, m, lo), np.where(baixo, hi, m)
    _, dp, t = forcas(lo, s, r, b, solo, **op)
    return lo, dp, t
