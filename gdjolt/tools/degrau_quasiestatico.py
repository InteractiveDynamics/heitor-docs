#!/usr/bin/env python3
"""Conta quasi-estática do degrau, para validar o vehicle_probe.

Veículo 4x4 em 2D (vista de lado), rodas rígidas de raio r, entre-eixos L,
atrito de Coulomb mu em todos os contatos, torque à vontade em todas as rodas
e centro de massa no meio do entre-eixos, a uma altura e acima da linha dos
eixos. Sem mola, sem velocidade: é o limite de um carro que chega devagar.

Duas fases, e o degrau máximo é o menor dos dois:
  dianteira  o eixo da frente contra o degrau, o de trás no chão empurrando;
  traseira   o eixo da frente já em cima, puxando; o de trás contra o degrau.

O contato é na QUINA enquanto o degrau é mais baixo que o raio. Acima do
raio a roda encosta na PAREDE, na altura do próprio centro (normal horizontal,
o atrito puxa para cima) — é o que a telemetria do banco mostra.

Uso: python3 tools/degrau_quasiestatico.py [r L e]
     sem argumentos imprime o carro-caixa e o buggy para vários atritos.
"""
import math
import sys


def _contato(h, r):
    """Altura do contato, seno e cosseno da normal, distância horizontal."""
    yc = min(h, r)
    s = (r - yc) / r          # normal = (-cos, sen): aponta do contato para o centro
    c = math.sqrt(max(0.0, 1.0 - s * s))
    return yc, s, c, r * c


def sobe_dianteira(h, r, L, mu):
    """Eixo da frente contra o degrau, veículo nivelado (CG no meio)."""
    if h >= 2 * r:
        return False
    yc, s, c, d = _contato(h, r)
    # Momento em torno do contato traseiro (no chão): só a roda da frente e o peso.
    k = (L + d) * (s + mu * c) + yc * (c - mu * s)
    n1 = (L / 2) / k                    # normal na roda da frente (peso = 1)
    n2 = 1.0 - n1 * (s + mu * c)        # normal na roda de trás
    if n2 < 0:
        return False
    empurrao = n1 * (c - mu * s)        # o que o eixo de trás precisa empurrar
    return empurrao <= mu * n2 + 1e-12


def sobe_traseira(h, r, L, mu, e):
    """Eixo da frente em cima (a h), o de trás contra o degrau; inclinado."""
    if h >= 2 * r:
        return False
    yc, s, c, d = _contato(h, r)
    sb = h / L
    cb = math.sqrt(1.0 - sb * sb)
    xg = L * cb / 2 - e * sb            # o CG recua quando o nariz sobe
    # Momento em torno do contato traseiro (d, yc).
    n2 = (xg - d) / ((L * cb - d) - mu * (h - yc))   # roda da frente, em cima
    n1 = (1.0 - n2) / (s + mu * c)                   # roda de trás, no degrau
    if n1 < 0 or n2 < 0:
        return False
    return n1 * (c - mu * s) <= mu * n2 + 1e-12


def _maior(ok):
    lo, hi = 0.0, 2.0
    for _ in range(60):
        m = (lo + hi) / 2
        if ok(m):
            lo = m
        else:
            hi = m
    return lo


def degrau_max(r, L, mu, e):
    """(dianteira, traseira): o maior degrau de cada fase, em metros."""
    f = _maior(lambda h: sobe_dianteira(h, r, L, mu))
    t = _maior(lambda h: sobe_traseira(h, r, L, mu, e))
    return f, t


if __name__ == "__main__":
    if len(sys.argv) == 4:
        casos = [("pedido", *map(float, sys.argv[1:]))]
    else:
        # e = altura do CG acima dos eixos. Chassi de 1300 kg com o CG no fundo
        # da caixa (0,67 m parado no carro, 0,717 m no buggy) e rodas de 50 kg:
        # dá 0,32 m nos dois.
        casos = [("carro-caixa", 0.30, 2.80, 0.32), ("buggy", 0.347, 2.172, 0.32)]
    for nome, r, L, e in casos:
        print(f"{nome}: r = {r} m · L = {L} m · e = {e} m")
        print("   mu  | dianteira | traseira | degrau máx")
        for mu in (0.4, 0.5, 0.6, 0.7, 0.8, 1.0):
            f, t = degrau_max(r, L, mu, e)
            print(f"  {mu:4.2f} |   {f:5.3f}   |  {t:5.3f}   |   {min(f, t):5.3f}")
