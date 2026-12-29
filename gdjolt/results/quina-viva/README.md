# Degraus do carro e do buggy com quina viva

**Resposta:** o Jolt arredondava a quina do degrau com raio de 50 mm, e isso ajudava as rodas a subir. Com quina viva e atrito 0,7, o carro sobe de 0,26 a 0,28 m (a página dizia 0,30) e o buggy sobe de 0,32 a 0,33 m (dizia 0,35). A 0,1 m/s, a conta de papel e o banco agora diferem no máximo 1,5 cm; antes eram até 5 cm.

## Como repetir

```bash
JOLT_ROOT=build/abi bash tools/build_probe.sh vehicle_probe
python3 tools/quina_viva.py            # retoma; com tudo pronto só imprime
python3 tools/quina_viva.py --tabelas  # mais inclinação, patinação, penetração e pulo
```

Medido em 29/12/2026, 3.874 execuções do banco. Para refazer do zero, apague `medidas.csv`.

- `medidas.csv`: uma linha por montagem e altura, com o comando que a gerou.
- `limites.csv`: o maior degrau de cada série, em cm.

## Regras

- **Controle.** Cada série também roda com a quina padrão do Jolt (`quina_mm` = 50). Os 355 valores publicados que têm par na campanha saíram iguais, então a diferença vem só da quina.
- **Limite** é a maior altura, de 1 em 1 cm, sem nenhuma falha abaixo dela. As subidas isoladas acima aparecem entre parênteses. A busca vai de 5 a 50 cm; "+" é o teto dela.
- **Tempo.** 4, 8 e 16 sub-passos na quina viva (4 e 8 na série a 0,05 m/s). O critério é não mudar mais de 1 cm ao dobrar.
- `--threads=0` só acelera: a saída é a mesma.

## Onde o critério de 1 cm falhou (quina viva, 4 / 8 / 16 sub-passos, cm)

| série | montagem | limite |
|---|---|---|
| Terra, μ 0,7 | carro | 27 / 26 / 28 |
| Terra, μ 0,7 | bogie | 32 / 32 / 30 |
| Terra, μ 1 | bogie | 38 / 44 / 44 |
| Terra, μ 0,5 | carro | 23 / 21 / 21 |
| Terra, motor constante de 1000 N·m | carro | 30 / 28 / 29 |
| Lua, μ 1 | buggy | 48 / 50+ / 50+ |
| Lua, μ 0,7 | carro | 32 / 34 / 41 |
| Lua, motor DC de 550 N·m | bogie | 30 / 32 / 29 |
| Lua, motor DC de 183 N·m | rocker | 28 / 26 / 29 |
| Lua, motor DC de 183 N·m | carro | 31 / 50+ / 27 |
| Lua, motor DC de 183 N·m | buggy | 34 / 32 / 31 |

As outras séries mudam no máximo 1 cm. **As linhas da Lua com o carro (μ 0,7 e motor de 183 N·m) não convergiram:** não use um número único delas.

## A penetração também era a quina

O banco mede a penetração contra um degrau de canto reto. Com a quina arredondada, faltava material no canto, até 50 × (√2 − 1) = 21 mm, e a roda que passava por ali contava como "dentro". Com quina viva, a penetração do carro e do buggy cai de até 22 mm para no máximo 2 mm.
