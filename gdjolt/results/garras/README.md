# Rover com garras na roda e motor que pesa

O explorador comparou 227 projetos com roda lisa e motor sem peso. Aqui, 60 deles rodam de novo, com os mesmos parâmetros, com garra e com motor que pesa.

## Respostas

As conclusões de ontem resistem. Números da Lua, com 60 projetos pareados, salvo indicação.

1. **A ordem muda?** Quase nada. Com garra, a correlação de Spearman com ontem é 0,973, e 5 de 1452 pares se invertem. Oito dos 10 melhores continuam entre os 10. Somando o motor no piso, também 0,973 e 3 inversões.
2. **O raio continua mandando?** Na Lua, sim: PRCC de 0,80 na rampa, igual a ontem. O torque se aproxima, de 0,64 para 0,72. Entre os 46 projetos com motor de sobra, o raio fica em 0,96. **Na Terra, não, e ontem também não** nestes 60: quem manda é o torque (0,90), porque 34 deles têm motor fraco para o peso de lá.
3. **O p044 ainda ganha do Pragyan?** Sim, nas oito rodadas novas. Com garra, sobe 27° contra 22° na Lua e 23° contra 18° na Terra. A menor vantagem é de 3°, com garra de 8 mm nos dois ou com o motor no teto. Contra o Pragyan de 26 kg sem motor somado, o p044 com motor no teto ainda ganha por 26° a 22°.
4. **Quanto a garra dá?** 5° para cada um dos dois, na Lua. No degrau, 2 cm para o Pragyan e 1 cm para o p044. A mediana dos 60 é 4°, mas depende do motor: 4° para quem tem folga e **zero para os 9 projetos de motor mais fraco**.

O peso do motor quase não mexe na rampa: mediana de 0°, no piso e no teto.

**Os degraus daqui têm a quina arredondada do Jolt, de até 50 mm.** Com quina viva, todos sobem menos ([dados do explorador](../../tools/explorador/dados/projetos.csv)). Compare os degraus desta página só entre si. As rampas não mudam.

![Rampa máxima na Lua, ontem contra hoje, em dois quadros: com garra; com garra e motor que pesa](antes_depois.svg)

**O valor absoluto da rampa é otimista.** Contra o ensaio de Ding, a roda *lisa* do banco puxa 2,5 vezes o medido com 60 % de patinação, e é nessa faixa que o rover trabalha no limite. Isso já valia ontem. Confie na comparação entre projetos mais do que nos graus.

## Ordem dos projetos

"Invertido" é o par separado por 2° ou mais ontem e por 2° ou mais hoje, no sentido oposto. Diferença de 1° é ruído: a busca anda de 1 em 1 grau.

<!-- auto:ordem -->

| Rodada | Corpo | Projetos | Spearman da rampa | Pares invertidos (≥ 2°) | Seguem nos 10 melhores | Rampa: mediana (extremos) | Degrau: mediana (extremos) |
|---|---|---|---|---|---|---|---|
| garra (`arco`) | Lua | 60 | 0,973 | 5 de 1452 | 8 de 10 | 4° (−1 a 8) | 1 cm (−1 a 3) |
| garra (`bekker`) | Lua | 24 | 0,965 | 1 de 230 | — | 2° (−1 a 7) | 1 cm (−1 a 2) |
| garra de 8 mm em todos | Lua | 24 | 0,969 | 0 de 230 | — | 3° (0 a 5) | 1 cm (−1 a 3) |
| garra + motor, piso | Lua | 60 | 0,973 | 3 de 1452 | 8 de 10 | 3,5° (−1 a 7) | 1 cm (0 a 3) |
| garra + motor, teto | Lua | 24 | 0,91 | 7 de 230 | — | 3° (−1 a 9) | 1 cm (0 a 3) |
| só motor, piso | Lua | 60 | 0,997 | 0 de 1452 | 10 de 10 | 0° (−1 a 1) | 0 cm (−1 a 2) |
| só motor, teto | Lua | 24 | 0,961 | 1 de 230 | — | 0° (−1 a 3) | 0 cm (0 a 2) |
| garra (`arco`) | Terra | 60 | 0,992 | 0 de 1322 | 9 de 10 | 0° (0 a 7) | 0 cm (−2 a 4) |

<!-- /auto -->

Refazer: `python3 tools/garras/relatorio.py` (de `gdjolt/`). As rodadas de 24 projetos são controles e usam os primeiros da mesma lista.

## Quanto a garra dá para cada um

Ganho de rampa sobre ontem, por folga do motor: o torque limite dividido por (peso por roda × raio da roda). Mediana e extremos.

<!-- auto:folga -->

| Rodada | Corpo | abaixo de 0,35 | de 0,35 a 1 | acima de 1 |
|---|---|---|---|---|
| garra (`arco`) | Lua | 0° (−1 a 0), 9 projetos | 2° (1 a 4), 12 projetos | 4° (1 a 8), 39 projetos |
| garra (`bekker`) | Lua | −0,5° (−1 a 0), 4 projetos | 2° (0 a 3), 5 projetos | 2° (1 a 7), 15 projetos |
| garra de 8 mm em todos | Lua | 0° (0 a 0), 4 projetos | 3° (2 a 5), 5 projetos | 3° (2 a 5), 15 projetos |
| garra + motor, piso | Lua | 0° (−1 a 0), 9 projetos | 2° (1 a 4), 12 projetos | 4° (2 a 7), 39 projetos |
| garra + motor, teto | Lua | −0,5° (−1 a 0), 4 projetos | 2° (1 a 4), 5 projetos | 4° (2 a 9), 15 projetos |
| só motor, piso | Lua | 0° (−1 a 0), 9 projetos | 0° (0 a 0), 12 projetos | 0° (−1 a 1), 39 projetos |
| só motor, teto | Lua | −0,5° (−1 a 0), 4 projetos | 0° (−1 a 0), 5 projetos | 0° (−1 a 3), 15 projetos |
| garra (`arco`) | Terra | 0° (0 a 1), 34 projetos | 1,5° (1 a 4), 8 projetos | 4° (1 a 7), 18 projetos |

<!-- /auto -->

## O raio continua mandando?

Correlação parcial de postos (PRCC), de −1 a +1, com intervalo de 95 %. "Ontem" foi recalculado nos mesmos projetos. "Motor de sobra" é torque acima de 0,6 do peso por roda vezes o raio.

<!-- auto:raio -->

| Rodada | Corpo | Grupo | Medida | Raio ontem (95 %) | Raio hoje (95 %) | Maior entre os outros, hoje |
|---|---|---|---|---|---|---|
| garra (`arco`) | Lua | todos (60) | rampa | 0,8 (0,66 a 0,9) | 0,8 (0,66 a 0,9) | Torque por roda 0,72 |
| garra (`arco`) | Lua | todos (60) | degrau | 0,78 (0,65 a 0,88) | 0,73 (0,59 a 0,84) | Torque por roda 0,7 |
| garra (`arco`) | Lua | motor de sobra (46) | rampa | 0,97 (0,93 a 0,99) | 0,96 (0,9 a 0,98) | Massa −0,5 |
| garra (`arco`) | Lua | motor de sobra (46) | degrau | 0,95 (0,88 a 0,97) | 0,87 (0,74 a 0,94) | Massa −0,36 |
| garra + motor, piso | Lua | todos (60) | rampa | 0,8 (0,66 a 0,9) | 0,81 (0,67 a 0,9) | Torque por roda 0,73 |
| garra + motor, piso | Lua | todos (60) | degrau | 0,78 (0,65 a 0,88) | 0,77 (0,63 a 0,87) | Torque por roda 0,73 |
| garra + motor, piso | Lua | motor de sobra (46) | rampa | 0,97 (0,93 a 0,99) | 0,95 (0,9 a 0,98) | Massa −0,54 |
| garra + motor, piso | Lua | motor de sobra (46) | degrau | 0,95 (0,88 a 0,97) | 0,9 (0,82 a 0,95) | Massa −0,43 |
| só motor, piso | Lua | todos (60) | rampa | 0,8 (0,66 a 0,9) | 0,8 (0,67 a 0,9) | Torque por roda 0,64 |
| só motor, piso | Lua | todos (60) | degrau | 0,78 (0,65 a 0,88) | 0,77 (0,62 a 0,87) | Torque por roda 0,72 |
| só motor, piso | Lua | motor de sobra (46) | rampa | 0,97 (0,93 a 0,99) | 0,97 (0,93 a 0,99) | Massa −0,46 |
| só motor, piso | Lua | motor de sobra (46) | degrau | 0,95 (0,88 a 0,97) | 0,93 (0,85 a 0,96) | Massa −0,3 |
| garra (`arco`) | Terra | todos (60) | rampa | 0,11 (−0,24 a 0,42) | 0,15 (−0,17 a 0,46) | Torque por roda 0,9 |
| garra (`arco`) | Terra | todos (60) | degrau | 0,08 (−0,24 a 0,34) | 0,09 (−0,21 a 0,33) | Torque por roda 0,86 |

<!-- /auto -->

## p044 contra Pragyan

Rampa máxima, degrau máximo e massa total com os motores.

<!-- auto:duelo -->

| Corpo | Rodada | Pragyan | p044 | Vantagem do p044 |
|---|---|---|---|---|
| Lua | roda lisa, motor sem peso (ontem) | 17° · 9 cm · 26 kg | 22° · 16 cm · 14,4 kg | 5° · 7 cm |
| Lua | garra (`arco`) | 22° · 11 cm · 26 kg | 27° · 17 cm · 14,4 kg | 5° · 6 cm |
| Lua | garra (`bekker`) | 21° · 11 cm · 26 kg | 28° · 17 cm · 14,4 kg | 7° · 6 cm |
| Lua | garra de 8 mm em todos | 22° · 10 cm · 26 kg | 25° · 17 cm · 14,4 kg | 3° · 7 cm |
| Lua | garra + motor, piso | 21° · 11 cm · 27,9 kg | 27° · 17 cm · 15 kg | 6° · 6 cm |
| Lua | garra + motor, teto | 23° · 11 cm · 32,9 kg | 26° · 17 cm · 16,8 kg | 3° · 6 cm |
| Lua | só motor, piso | 17° · 9 cm · 27,9 kg | 22° · 17 cm · 15 kg | 5° · 8 cm |
| Lua | só motor, teto | 17° · 10 cm · 32,9 kg | 22° · 17 cm · 16,8 kg | 5° · 7 cm |
| Terra | roda lisa, motor sem peso (ontem) | 14° · 9 cm · 26 kg | 19° · 13 cm · 14,4 kg | 5° · 4 cm |
| Terra | garra (`arco`) | 18° · 10 cm · 26 kg | 23° · 13 cm · 14,4 kg | 5° · 3 cm |

<!-- /auto -->

Os 26 kg publicados do Pragyan já incluem os motores dele. Somar motor de novo conta duas vezes. O adversário mais duro para o p044 com motor é, por isso, o Pragyan da linha "garra", com 26 kg.

## Altura da garra

12 garras, só rampa. Com a **mesma altura** nos dois, a garra é relativamente maior na roda pequena.

![Rampa máxima contra a altura da garra, de 0 a 16 mm, para p044 e Pragyan, na Lua e na Terra](alturas.svg)

<!-- auto:alturas -->

| Projeto | Corpo | Fórmula | 0 mm | 4 mm | 8 mm | 12 mm | 16 mm |
|---|---|---|---|---|---|---|---|
| pragyan | Lua | `arco` | 17° | 19° | 22° | 23° | 25° |
| pragyan | Lua | `bekker` | 17° | 19° | 21° | 22° | 23° |
| pragyan | Terra | `arco` | 14° | 16° | 18° | 20° | 21° |
| pragyan | Terra | `bekker` | 14° | 15° | 16° | 18° | 19° |
| p044 | Lua | `arco` | 22° | 24° | 25° | 27° | 28° |
| p044 | Lua | `bekker` | 22° | 25° | 26° | 28° | 29° |
| p044 | Terra | `arco` | 19° | 20° | 22° | 22° | 23° |
| p044 | Terra | `bekker` | 19° | 21° | 22° | 22° | 23° |

<!-- /auto -->

## O modelo de garra

Duas fórmulas em `src/lunar_soil.h`, desligadas por padrão. `h` é a altura, `N` o número, `r` o raio, `b` a largura:

- **`arco`** multiplica a tensão de cisalhamento por `1 + min(N·h/(2πr), 0,6)`. É a correção empírica do [RoverDevKit, eq. 7](https://arxiv.org/pdf/2606.21755).
- **`bekker`** multiplica a coesão por `1 + 2h/b` e o atrito por `1 + 0,64·(h/b)·atan(b/h)` ([aula de Maryland, slide 22](https://spacecraft.ssl.umd.edu/academics/788XF24/788XF24L08.terramechanics2.pdf)). O cisalhamento age em `r + 0,5h` ([Lopez-Arreguin 2019](https://opus.bibliothek.uni-wuerzburg.de/opus4-wuerzburg/files/20249/Lopez-Arreguin_ResultsInEngineering_2019.pdf)). O efeito cresce em reta até o número mínimo de garras de [Skonieczny 2012](https://publications.ri.cmu.edu/storage/publications/pub_files/2012/10/SkoniecznyIROS2012.pdf); a reta é suposição minha.

**Garra zero não muda nada:** 44 de 44 casos saem idênticos, byte a byte, aos do binário do commit `1f6d359`. São todos os modos do banco, para Pragyan e p044, na Lua e na Terra, sem opção e com garra e motor em zero.
Comando: `JOLT_ROOT=build/abi python3 tools/garras/conferir.py --parte zero`.

### Contra ensaio publicado

Roda isolada, carga e patinação impostas. O ganho é a tração com garra menos a tração lisa.

<!-- auto:ensaio -->

| Ensaio | Patinação | Lisa medida (N) | Lisa no banco (N) | Ganho medido (N) | Ganho `arco` | Ganho `bekker` | Erro `arco` | Erro `bekker` |
|---|---|---|---|---|---|---|---|---|
| Ding 2011 | 0 % | −6,5 | −2,4 | 0 | 0,9 | 4,4 | — | — |
| Ding 2011 | 10 % | 11 | 11 | 3 | 4,9 | 4,1 | 64 % | 37 % |
| Ding 2011 | 20 % | 14,5 | 20,2 | 5,5 | 7,6 | 4 | 39 % | −27 % |
| Ding 2011 | 30 % | 15 | 26,7 | 7 | 9,5 | 3,7 | 36 % | −48 % |
| Ding 2011 | 40 % | 15 | 31,4 | 8 | 10,8 | 3,4 | 36 % | −57 % |
| Ding 2011 | 60 % | 15 | 37,6 | 9,5 | 12,6 | 3,2 | 32 % | −66 % |
| Wang e Han 2016 | 10 % | −0,5 | 9 | 8,2 | 5 | 3,8 | −38 % | −54 % |
| Wang e Han 2016 | 20 % | 1 | 15,9 | 8 | 6,9 | 4,1 | −14 % | −48 % |
| Wang e Han 2016 | 30 % | 2 | 21,2 | 8 | 8,3 | 4,6 | 4 % | −43 % |
| Wang e Han 2016 | 40 % | 2,5 | 25,5 | 10,2 | 9,4 | 5,3 | −8 % | −48 % |
| Wang e Han 2016 | 50 % | 0,5 | 28,9 | 5,9 | 10,3 | 6,3 | 74 % | 6 % |

<!-- /auto -->

Comando: `python3 tools/garras/conferir.py --parte roda`.

- A regra para escolher a fórmula foi fixada antes do resultado: menor erro mediano no ganho contra Ding. Deu `arco`, com 36 %, contra 48 % da `bekker`. A `arco` exagera o ganho em Ding; a `bekker` fica abaixo dele.
- O ganho da `bekker` cai com a patinação, e o medido sobe.
- Os pontos de Ding (2011) e de Wang e Han (2016) foram lidos de figuras por terceiros ([RoverDevKit](https://github.com/Space-Infrastructure-Lab/roverdevkit)), sem erro informado. Não li o artigo original de Ding.
- Em Wang e Han o solo é tão firme que o modelo erra a roda lisa por mais de 8 N em todas as patinações. O acerto do ganho ali vale pouco.
- **Tendência:** de 0 a 16 mm a tração nunca cai. Com o número de garras, ela para de subir no número mínimo (`bekker`) ou no teto de 0,6 (`arco`). Dados em `tools/garras/dados/roda_tendencia.csv`.

### O que ele não cobre

- A garra batendo na quina do degrau: ali a roda continua um cilindro liso. O ganho no degrau vem só das rodas que ainda estão no solo e é o número menos confiável daqui.
- Cada garra entrando e saindo do solo, solo empurrado, e o afundamento extra por patinar. Em Ding esse afundamento chega a 27 mm com garra; no banco fica perto de 7 mm.
- Massa, desgaste e enchimento da garra.

## O motor que pesa

`--massa-motor` soma uma massa no cubo de cada roda, por cima da massa do projeto. O padrão é zero.

| Regra | Massa por roda | 2,63 N·m (p044) | 10 N·m (Pragyan) | Fonte |
|---|---|---|---|---|
| Piso | `0,052·T^0,79` kg | 0,11 kg | 0,32 kg | Só o redutor: maxon [GP 22 C](https://www.maxongroup.com/medias/sys_master/root/9410429255710/GP-22-C.pdf), [GP 32 C](https://www.maxongroup.com/medias/sys_master/root/9406824710174/GP-32-C.pdf), [GP 42 C](https://www.maxongroup.com/medias/sys_master/root/9406824972318/GP-42-C.pdf), [GP 52 C](https://www.maxongroup.com/medias/sys_master/root/9406825234462/GP-52-C.pdf) |
| Teto | `0,15 + 0,10·T` kg | 0,41 kg | 1,15 kg | Motor e redutor, regra do RoverDevKit |

As fichas dão só o redutor, sem o motor. Por isso o piso é otimista e o teto entra como controle. A massa a mais fica no cubo, então o centro de massa também desce, e isso ajuda na rampa.

Sozinho, o motor quase não muda o limite: mediana de 0° na rampa e de 0 cm no degrau, nas duas regras. Uma explicação provável é que o peso a mais aumenta junto a carga e a tração; não isolei a causa. O custo do motor aparece na massa total (o Pragyan vai a 32,9 kg no teto), não na rampa.

## Suposições

- Garra de 12 lâminas com `h = 0,094·r`: 8 mm no Pragyan e 12,4 mm no p044. Com essa regra a `arco` dá o **mesmo fator, 1,18, a todos os projetos**, o que por si só ajuda a manter a ordem. Os controles com 8 mm em todos e com a `bekker` existem para testar isso.
- Os 8 mm e as 12 garras do Pragyan vêm da tabela do RoverDevKit, que cita a ISRO. Não vi o original.
- O p217 é caso de fronteira: acima de 27° ele só rasteja (de 7 a 11 cm em 10 s, com corte em 5 cm). O +8° dele é o ganho menos firme da lista.
- A busca do limite supõe que quem sobe x° sobe menos que x°. Simulei todos os graus a até 3° do limite em 19 projetos, com e sem garra: a busca acertou nos 38 casos (`refazer.py --fase vizinhos --quantos 20`). **Falhou no p040 com motor no teto:** só com o motor, ele não sobe 16° e sobe 17°. Por isso o +9° dele não é confiável, e as rodadas do teto têm erro maior que 1°.
- Os 60 projetos incluem de propósito toda a frente de Pareto da Lua. Não são uma amostra ao acaso dos 227.

## Texto sugerido para a página do explorador

Não editei a página. Sugestão, para depois de você conferir:

> **E com garra na roda?** Refiz 60 dos projetos com 12 garras, de altura proporcional ao raio (8 mm no Pragyan). A rampa máxima na Lua sobe 4° na mediana, e a ordem dos projetos quase não muda (Spearman 0,97). O Pragyan vai de 17° para 22° e o p044, de 22° para 27°. A garra só ajuda quem tem motor: nos 9 projetos de torque mais baixo, o ganho é zero. O peso do motor, de 0,1 a 1,2 kg por roda nos dois rovers, não muda essas conclusões.
>
> O efeito da garra vem de uma correção empírica. Contra o ensaio de Ding et al. (2011), ela erra o ganho de tração em 36 % na mediana, para mais.

## Refazer

De `gdjolt/`:

```bash
JOLT_ROOT=build/abi ./tools/build_probe.sh rover_probe
./tools/garras/campanha.sh               # levou ~1 h; retoma do cache
python3 tools/garras/relatorio.py       # tabelas e gráficos, sem simular
```

A extensão do Godot não foi recompilada. O nó do rover continua com roda lisa.

## Todos os projetos

Rampa em graus / degrau em cm.

<!-- auto:projetos -->

| Projeto | Raio (cm) | Massa (kg) | Torque (N·m) | Ontem, Lua | garra (`arco`), Lua | garra (`bekker`), Lua | garra de 8 mm em todos, Lua | só motor, piso, Lua | garra + motor, piso, Lua | garra + motor, teto, Lua | garra (`arco`), Terra | Ontem, Terra |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pragyan | 8,5 | 26 | 10 | 17°/9 | 22°/11 | 21°/11 | 22°/10 | 17°/9 | 21°/11 | 23°/11 | 18°/10 | 14°/9 |
| p044 | 13,2 | 14,4 | 2,63 | 22°/16 | 27°/17 | 28°/17 | 25°/17 | 22°/17 | 27°/17 | 26°/17 | 23°/13 | 19°/13 |
| p010 | 7,8 | 45,4 | 0,11 | −1°/0 | −1°/0 | −1°/0 | −1°/0 | −1°/0 | −1°/0 | −1°/0 | −1°/0 | −1°/0 |
| p088 | 8,6 | 44,6 | 17,3 | 18°/10 | 22°/12 | 20°/11 | 21°/11 | 17°/11 | 22°/12 | 21°/11 | 18°/10 | 13°/9 |
| p040 | 7,1 | 23,4 | 4,07 | 15°/7 | 19°/8 | 19°/9 | 20°/8 | 15°/8 | 20°/9 | 24°/9 | 15°/4 | 10°/4 |
| p217 | 11,8 | 29,7 | 9,9 | 21°/14 | 29°/13 | 28°/13 | 24°/13 | 21°/13 | 27°/14 | 27°/15 | 25°/10 | 18°/10 |
| p169 | 12,5 | 48 | 0,52 | 10°/4 | 10°/5 | 9°/5 | 10°/5 | 10°/4 | 10°/5 | 9°/4 | −1°/0 | −1°/0 |
| p092 | 9,9 | 25,4 | 3,19 | 20°/11 | 24°/13 | 22°/12 | 23°/13 | 20°/12 | 24°/13 | 24°/13 | 18°/10 | 16°/9 |
| p195 | 5,8 | 18,5 | 0,25 | 16°/6 | 20°/6 | 18°/6 | 21°/6 | 16°/6 | 20°/6 | 20°/6 | −1°/0 | −1°/0 |
| p192 | 13,5 | 37,2 | 1,44 | 23°/14 | 27°/14 | 25°/15 | 26°/14 | 23°/14 | 27°/14 | 26°/14 | 0°/0 | −1°/0 |
| p225 | 9,7 | 34,7 | 0,13 | 2°/1 | 2°/1 | 1°/1 | 2°/1 | 2°/1 | 2°/1 | 1°/1 | −1°/0 | −1°/0 |
| p160 | 10,3 | 47,4 | 1,12 | 19°/11 | 22°/11 | 21°/11 | 22°/11 | 19°/11 | 22°/11 | 22°/11 | −1°/0 | −1°/0 |
| p031 | 6,4 | 17,7 | 0,18 | 16°/4 | 17°/5 | 16°/4 | 18°/4 | 16°/4 | 17°/5 | 17°/4 | −1°/0 | −1°/0 |
| p034 | 13 | 21,4 | 7,06 | 22°/15 | 26°/17 | 26°/16 | 24°/16 | 21°/16 | 25°/17 | 25°/17 | 23°/11 | 18°/13 |
| p215 | 5,3 | 41,1 | 12,09 | 13°/4 | 16°/5 | 14°/4 | 18°/7 | 12°/4 | 16°/5 | 15°/7 | 10°/4 | 6°/3 |
| p011 | 10,6 | 38,8 | 1,77 | 21°/11 | 26°/11 | 23°/11 | 25°/11 | 21°/11 | 26°/11 | 26°/11 | 3°/1 | 3°/0 |
| p151 | 6,6 | 15,8 | 0,16 | 17°/4 | 20°/5 | 18°/5 | 21°/5 | 17°/4 | 20°/5 | 19°/4 | −1°/0 | −1°/0 |
| p004 | 8,4 | 38 | 0,14 | 0°/1 | 0°/1 | 0°/1 | 0°/1 | 0°/1 | 0°/1 | 0°/1 | −1°/0 | −1°/0 |
| p240 | 9 | 21,8 | 1,59 | 18°/9 | 22°/12 | 21°/10 | 21°/11 | 18°/9 | 22°/12 | 22°/10 | 11°/3 | 10°/3 |
| p177 | 6,2 | 25 | 0,99 | 15°/6 | 18°/7 | 17°/6 | 20°/7 | 15°/6 | 18°/7 | 18°/7 | 5°/0 | 4°/0 |
| p029 | 13,4 | 35,8 | 1,72 | 22°/14 | 26°/15 | 26°/15 | 24°/15 | 22°/14 | 26°/15 | 26°/16 | 0°/0 | 0°/0 |
| p050 | 5,2 | 15,4 | 6,21 | 13°/3 | 16°/5 | 15°/5 | 18°/5 | 13°/4 | 16°/5 | 16°/6 | 11°/4 | 7°/2 |
| p173 | 13,4 | 11 | 0,21 | 20°/10 | 22°/11 | 23°/11 | 22°/11 | 20°/10 | 22°/11 | 21°/10 | −1°/0 | −1°/0 |
| p056 | 7,1 | 13,1 | 0,4 | 17°/7 | 20°/10 | 19°/9 | 21°/10 | 17°/7 | 20°/10 | 20°/10 | 0°/0 | 0°/0 |
| p113 | 8,1 | 22,5 | 0,11 | 6°/1 | 5°/1 | — | — | 5°/1 | 5°/1 | — | −1°/0 | −1°/0 |
| p009 | 9,2 | 13,7 | 2,54 | 20°/12 | 24°/15 | — | — | 20°/12 | 24°/14 | — | 20°/12 | 16°/8 |
| p099 | 7,7 | 35 | 8,42 | 16°/8 | 20°/10 | — | — | 16°/7 | 20°/8 | — | 15°/9 | 11°/7 |
| p037 | 11,4 | 43 | 2,06 | 23°/11 | 25°/11 | — | — | 23°/11 | 26°/11 | — | −1°/0 | −1°/0 |
| p154 | 5,8 | 23,6 | 0,26 | 14°/4 | 18°/5 | — | — | 14°/5 | 18°/5 | — | −1°/0 | −1°/0 |
| p115 | 12,1 | 27,9 | 0,63 | 21°/12 | 23°/12 | — | — | 21°/12 | 23°/12 | — | −1°/0 | −1°/0 |
| p238 | 8,6 | 33,9 | 2,77 | 17°/9 | 21°/11 | — | — | 17°/11 | 21°/10 | — | 11°/4 | 9°/4 |
| p196 | 10,4 | 46,6 | 0,1 | −1°/0 | −1°/0 | — | — | −1°/0 | −1°/0 | — | −1°/0 | −1°/0 |
| p164 | 8,8 | 31 | 0,91 | 18°/10 | 23°/10 | — | — | 18°/10 | 23°/10 | — | −1°/0 | −1°/0 |
| p110 | 6 | 17,1 | 2,02 | 15°/7 | 19°/8 | — | — | 15°/7 | 19°/8 | — | 14°/7 | 10°/6 |
| p025 | 13,2 | 24,7 | 1,27 | 22°/14 | 27°/16 | — | — | 22°/14 | 28°/16 | — | 2°/1 | 2°/1 |
| p060 | 6,5 | 39,6 | 0,28 | 12°/3 | 14°/3 | — | — | 12°/3 | 14°/3 | — | −1°/0 | −1°/0 |
| p109 | 11,4 | 31,9 | 0,82 | 20°/11 | 23°/12 | — | — | 20°/11 | 23°/12 | — | −1°/0 | −1°/0 |
| p008 | 7,7 | 24,2 | 16,35 | 17°/10 | 22°/10 | — | — | 17°/10 | 24°/10 | — | 18°/7 | 14°/8 |
| p207 | 13,5 | 25 | 15,2 | 25°/13 | 26°/13 | — | — | 24°/13 | 27°/13 | — | 24°/8 | 23°/8 |
| p176 | 11,2 | 20,1 | 0,11 | 3°/2 | 3°/2 | — | — | 3°/2 | 3°/2 | — | −1°/0 | −1°/0 |
| p209 | 9,8 | 32,8 | 10,25 | 19°/11 | 23°/12 | — | — | 19°/11 | 23°/13 | — | 19°/11 | 15°/10 |
| p081 | 6,1 | 15,4 | 0,11 | 16°/3 | 18°/4 | — | — | 16°/3 | 18°/3 | — | −1°/0 | −1°/0 |
| p153 | 13,6 | 24,5 | 17,93 | 22°/14 | 27°/14 | — | — | 23°/14 | 28°/15 | — | 23°/11 | 18°/12 |
| p063 | 6 | 27,2 | 0,3 | 14°/5 | 16°/5 | — | — | 14°/5 | 16°/5 | — | −1°/0 | −1°/0 |
| p089 | 12,7 | 49,1 | 3,69 | 21°/13 | 25°/15 | — | — | 20°/14 | 25°/14 | — | 7°/2 | 6°/2 |
| p198 | 8,8 | 41,4 | 1,19 | 17°/10 | 21°/11 | — | — | 17°/10 | 21°/10 | — | −1°/0 | −1°/0 |
| p247 | 15 | 45,5 | 0,22 | 0°/1 | 0°/1 | — | — | 0°/1 | 0°/1 | — | −1°/0 | −1°/0 |
| p091 | 10,1 | 42,8 | 6,39 | 19°/11 | 25°/12 | — | — | 19°/13 | 23°/12 | — | 15°/9 | 14°/9 |
| p206 | 6,3 | 14,9 | 5,88 | 15°/6 | 19°/7 | — | — | 15°/6 | 18°/7 | — | 14°/7 | 10°/4 |
| p033 | 12 | 34,6 | 1,22 | 22°/13 | 25°/13 | — | — | 22°/13 | 25°/13 | — | −1°/0 | −1°/0 |
| p155 | 5,1 | 26,8 | 13,13 | 13°/4 | 16°/5 | — | — | 13°/4 | 16°/5 | — | 10°/4 | 6°/2 |
| p182 | 9,7 | 16,4 | 0,8 | 20°/12 | 24°/13 | — | — | 20°/12 | 24°/13 | — | 6°/1 | 5°/1 |
| p137 | 8,1 | 39,2 | 1,64 | 17°/11 | 21°/12 | — | — | 17°/10 | 21°/11 | — | 4°/0 | 3°/0 |
| p138 | 7,7 | 28,2 | 0,14 | 6°/2 | 6°/2 | — | — | 6°/2 | 6°/2 | — | −1°/0 | −1°/0 |
| p057 | 10,1 | 32,5 | 0,6 | 20°/10 | 22°/10 | — | — | 20°/10 | 22°/10 | — | −1°/0 | −1°/0 |
| p159 | 7,5 | 48,4 | 3,06 | 16°/8 | 19°/9 | — | — | 16°/8 | 19°/9 | — | 9°/2 | 7°/2 |
| p043 | 14,1 | 25,7 | 1,52 | 23°/12 | 28°/12 | — | — | 23°/12 | 28°/13 | — | 4°/1 | 4°/1 |
| p246 | 6,7 | 32,3 | 15,72 | 14°/6 | 18°/6 | — | — | 14°/5 | 18°/7 | — | 12°/5 | 9°/4 |
| p144 | 10,8 | 29,8 | 1,37 | 21°/12 | 25°/14 | — | — | 21°/12 | 25°/15 | — | 3°/1 | 3°/1 |
| p038 | 9,8 | 46,1 | 10,66 | 18°/10 | 22°/11 | — | — | 18°/11 | 22°/11 | — | 18°/10 | 14°/10 |

<!-- /auto -->
