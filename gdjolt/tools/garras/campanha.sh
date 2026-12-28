#!/usr/bin/env bash
# Todas as fases, da mais para a menos importante, em lotes de até 20 min.
# Pode ser cortado e chamado de novo: o cache retoma. De gdjolt/:
#   ./tools/garras/campanha.sh
set -uo pipefail
cd "$(dirname "$0")/../.."
fase() {
	for _ in 1 2 3; do
		python3 tools/garras/refazer.py --limite-min 20 "$@"
		[ $? -eq 3 ] || return 0
	done
}
fase --fase garra
fase --fase alturas
fase --fase garra_piso
fase --fase bekker --quantos 24
fase --fase garra8 --quantos 24
fase --fase garra --corpo terra
fase --fase piso
fase --fase garra_teto --quantos 24
fase --fase teto --quantos 24
fase --fase vizinhos --quantos 20
echo FIM
