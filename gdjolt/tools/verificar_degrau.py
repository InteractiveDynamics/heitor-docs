#!/usr/bin/env python3
"""Conferência independente dos CSV de roda, rampas e solo. Só biblioteca padrão."""
import csv
import math
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path


def ler(pasta, nome, chaves):
    dados = {}
    with (pasta / (nome + ".csv")).open(encoding="utf-8", newline="") as f:
        for linha in csv.DictReader(f):
            chave = tuple(linha[k] for k in chaves)
            assert None not in linha and None not in linha.values(), (nome, chave)
            assert chave not in dados and linha["command"].startswith("gdjolt/build/tools/"), chave
            assert not {"nan", "inf", "-inf"} & set(linha.values()), chave
            dados[chave] = linha
    print(nome, len(dados))
    return dados


def perto(a, b, tol=1e-9):
    assert math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol), (a, b)


def conferir_rover(pasta):
    solo = ler(pasta, "solo", ["celula_m", "afundamento_m", "patinacao"])
    assert len(solo) == 18
    for z, s in product(["0.004", "0.008", "0.016"], ["0.05", "0.2", "0.6"]):
        par = [solo[cell, z, s] for cell in ("0.01", "0.005")]
        for campo, unidade in (("W", "N"), ("DP", "N"), ("T", "Nm")):
            integral = f"{campo}_integral_{unidade}"
            assert par[0][integral] == par[1][integral]
            for linha in par:
                perto(linha[f"d{campo}_{unidade}"],
                      float(linha[f"{campo}_grade_{unidade}"]) - float(linha[integral]))

    rampas = ler(pasta, "rampas", ["modo", "g_m_s2", "subpassos", "graus"])
    assert len(rampas) == 248
    for modo, g, sub in product(["rampa", "chegada"], ["1.62", "9.81"], ["8", "16"]):
        sequencias = defaultdict(list)
        for grau in range(31):
            linha = rampas[modo, g, sub, str(grau)]
            a, b, dz = (float(linha[k]) for k in ("dz_a_m", "dz_b_m", "dz_final_m"))
            perto(a+b, dz, 1e-6)
            chegada = modo == "chegada"
            assert linha["celula_m"] == "0.01"
            assert linha["alvo_m_s"] == ("0.2" if chegada else "0.1")
            assert bool(linha["freado_m"]) != chegada
            for corte in (5, 10, 20):
                classe = linha[f"classe_{corte}mm"]
                esperado = "sobe" if dz > corte/1000 and min(a, b) > 0 else "falha"
                if chegada:
                    traseiras = [float(linha[f"traseira{i}_inicio_m"]) for i in (2, 5)]
                    if min(traseiras) <= 2.5:
                        esperado = "sem_tempo"
                    elif classe == "fora_trecho":
                        esperado = classe
                    else:
                        assert float(linha["entrada_m_s"]) > 0
                        assert all(2.5 < float(linha[f"traseira{i}_fim_m"]) < 11 for i in (2, 5))
                assert esperado == classe, (modo, g, sub, grau, corte)
                if classe == "sobe":
                    sequencias[corte].append(grau)
        print(modo, g, sub, {k: (max(v) if v == list(range(max(v)+1)) else v) for k, v in sequencias.items()})


def conferir_roda(pasta):
    limites = ler(pasta, "limites", ["caso"])
    ensaios = ler(pasta, "tentativas", ["caso", "id"])
    contatos = ler(pasta, "contatos", ["caso", "id", "passo"])
    grupos = defaultdict(list)
    for (caso, _), linha in ensaios.items():
        assert linha["bruto"] in ("sobe", "falha", "queda", "prazo")
        assert (linha["valida"] == "1") == (not linha["motivo"])
        if linha["valida"] == "1":
            assert float(linha["guia_Ns"]) == 0
            assert float(linha["pico_torque_Nm"]) < float(linha["teto_Nm"])
            assert max(float(linha[k]) for k in ("pen_contato_m", "pen_perfil_m")) <= float(linha["epsilon_m"])
        if linha["fase"] == "controle":
            assert linha["valida"] == "1"
        else:
            grupos[caso].append(linha)
    assert set(grupos) == {k for k, in limites}
    repeticoes = {}
    ruido = defaultdict(list)
    for (caso, i, passo), linha in contatos.items():
        a = ensaios[caso, i]
        assert linha["command"] == a["command"] and linha["valida"] == a["valida"]
        fase, forma = a["fase"], a["forma"]
        if fase in ("L", "U", "rep_L", "rep_U"):
            repeticoes[caso, fase, passo] = {k: v for k, v in linha.items() if k != "id"}
        if a["bruto"] == "queda":
            assert linha["normais"] == "0"
            ruido[forma, "queda"].append(float(linha["J_Wdt"]))
        if linha["projecao"] == "1":
            perto(linha["mu_combinado"], a["mu"], 1e-6)
            perto(linha["residuo_Ns"], abs(float(linha["Jt_Ns"])) - float(a["mu"])*float(linha["Jn_Ns"]))
            peso_dt = float(a["massa_kg"])*float(a["g_m_s2"])/(60*int(a["subpassos"]))
            residuo = float(linha["residuo_Wdt"])
            perto(residuo, float(linha["residuo_Ns"])/peso_dt, 1e-6)
            if fase == "controle" and a["mu"] == "0":
                ruido[forma, "sem atrito"].append(residuo)
            if fase in ("L", "U") and linha["valida"] == "1":
                ruido[forma, "pontas"].append(residuo)
                ruido[forma, "troca de normal"].append(abs(residuo-float(linha["residuo_perfil_Wdt"])))
    for forma in ("cilindro", "esfera"):
        for nome in ("queda", "sem atrito", "pontas", "troca de normal"):
            print(forma, nome, "máximo em WΔt", max(ruido[forma, nome]))
        for raio in ("0.085", "0.3", "0.347"):
            zero = limites[f"base-{forma}-{raio}-0",]
            assert not zero["erro_L_pct"] and not zero["erro_U_pct"]
        for raio, mu in product(["0.085", "0.3", "0.347"], ["0.3", "0.4", "0.6", "0.8", "1", "1.2"]):
            series = ["base", "fino"]
            if mu in ("0.4", "1"):
                series += ["sub4", "sub16", "vel10", "vel60", "pos2", "pos12", "rapido", "lento", "arco"]
                if forma == "cilindro":
                    series.append("borda")
            for serie in series:
                assert (f"{serie}-{forma}-{raio}-{mu}",) in limites
    for (caso,), linha in limites.items():
        assert len(grupos[caso]) == int(linha["tentativas"])
        r, mu = float(linha["r_m"]), float(linha["mu"])
        ideal = r*(1-1/math.sqrt(1+mu**2))
        arco = float(linha["caixa_m"]) > 0
        if arco:
            assert not linha["h_ideal_m"] and not linha["erro_L_pct"] and not linha["erro_U_pct"]
        else:
            perto(linha["h_ideal_m"], ideal)
        if linha["estado"] != "ok":
            assert not linha["intervalo_m"]
            continue
        l, u = float(linha["L_m"]), float(linha["U_m"])
        assert 0 <= l < u < r and u-l <= 0.001*r + 1e-14
        perto(linha["intervalo_m"], u-l)
        for lado, h, bruto in (("L", l, "sobe"), ("U", u, "falha")):
            validos = [a for a in grupos[caso] if a["valida"] == "1" and a["bruto"] == bruto]
            alturas = [float(a["h_m"]) for a in validos]
            perto(h, (max if lado == "L" else min)(alturas))
            assert alturas.count(h) >= 2 and any(a["fase"] == lado for a in validos)
            for passo in range(1, 9):
                assert repeticoes[caso, lado, str(passo)] == repeticoes[caso, "rep_"+lado, str(passo)]
            perto(linha[lado+"_r"], h/r)
            if not arco:
                perto(linha["d"+lado+"_mm"], 1000*(h-ideal))
                if mu:
                    perto(linha["erro_"+lado+"_pct"], 100*(h/ideal-1))
    print(Counter(linha["estado"] for linha in limites.values()))


if __name__ == "__main__":
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results/roda-degrau"
    conferir_rover(pasta)
    conferir_roda(pasta)
