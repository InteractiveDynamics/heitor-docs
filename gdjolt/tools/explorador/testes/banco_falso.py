"""Banco de mentira para testar o motor sem física. `--modo=` escolhe o defeito."""
import json
import sys
import time

op = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
if "conta" in op:  # uma linha por execução de verdade
    with open(op["conta"], "a", encoding="utf-8") as f:
        f.write("x\n")
modo = op.get("modo", "ok")
if modo == "lento":
    time.sleep(30)
elif modo == "queda":
    sys.stderr.write("caiu de propósito\n")
    sys.exit(3)
elif modo == "lixo":
    print("isto não é JSON")
elif modo == "nan":
    print('{"sobe": true, "quebrou": false, "avanco_m": NaN}')
elif modo == "faltando":
    print("{}")
else:
    x = float(op.get("x", 0))
    print(json.dumps({"sobe": x <= 7, "quebrou": False, "x": x}))
