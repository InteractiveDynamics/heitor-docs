# Roda isolada, rampa e solo · 26 de dezembro de 2026

**A roda isolada superou a previsão em parte da matriz. Não detectei excesso de impulso de atrito acima do ruído dos controles.** Na roda pequena, reduzir a velocidade aproximou o limite da conta. A sensibilidade ao passo, à forma e à precisão de contato impede atribuir o desvio a um atrito maior. No carro ainda é preciso medir a força horizontal do outro eixo, a ação da suspensão e a transferência de carga.

A [dedução](deducao.md) vale para a partida em equilíbrio, com a roda tangente à quina, sob o peso e um binário, sem piso inferior nem empurrão do eixo. A simulação dá tempo para acelerar, deslizar e recuperar apoio. A menor diferença de altura que esta busca separa é da ordem de 0,001r. Não há interpretação estatística para essa resolução.

## Como repetir

GCC 16.2.1, C++17, biblioteca estática local em precisão simples. O cache do CMake anuncia 5.6.0, mas a rotina de verificação da biblioteca exige 0x400050601. Os cabeçalhos da tag 5.6.0 falharam em RegisterTypes. Usei o [snapshot de 13/out](https://github.com/jrouwe/JoltPhysics/tree/a4b24c3fadd7eade0435f27e9d6a07564273eb5f) com Core.h 5.6.1. Ele passou na verificação de ABI e nos controles do executável anterior. Os cabeçalhos locais e os binários ficam no build ignorado. Não recompilei as bibliotecas.

Da raiz, com esses cabeçalhos em gdjolt/build/abi/Jolt, execute em série.

```bash
(cd gdjolt && export JOLT_ROOT=build/abi && ./tools/build_probe.sh wheel_probe && ./build/tools/wheel_probe --sanity && ./tools/build_probe.sh rover_probe)
gdjolt/build/tools/wheel_probe --sweep --out=gdjolt/results/roda-degrau
python3 gdjolt/tools/verificar_degrau.py
```

O script usou `-O2 -fno-rtti -fno-exceptions` e espelhou do compile_commands.json os seguintes flags.

```text
-DJPH_OBJECT_STREAM -DJPH_USE_AVX -DJPH_USE_AVX2 -DJPH_USE_CPU_COMPUTE -DJPH_USE_F16C -DJPH_USE_FMADD -DJPH_USE_LZCNT -DJPH_USE_SSE4_1 -DJPH_USE_SSE4_2 -DJPH_USE_TZCNT -DNDEBUG -mavx2 -mbmi -mpopcnt -mlzcnt -mf16c -mfma
```

`tentativas.csv` (5 MB) e `contatos.csv` (7 MB) não são versionados. O comando com `--sweep` acima refaz os dois em pouco mais de um minuto.

Em [limites.csv](limites.csv), a chave é série-forma-raio-μ, por exemplo `base-esfera-0.085-1`. A coluna `command` refaz a busca. Em `tentativas.csv`, acrescente o id e rode o comando unitário. Em `contatos.csv`, acrescente o passo. Para gravar um caso isolado, acrescente `--out=gdjolt/build/avulso` ao comando. Esse modo gera os mesmos campos físicos com a chave local avulso.

## Alturas e erros por μ

A altura ideal é h* = r(1 − 1/√(1+μ²)). A busca usa apenas o movimento, com L para a maior subida sustentada e U para a falha seguinte. Cada par de erros é 100(h/h* − 1) nas duas pontas. Os valores completos e as diferenças em milímetros estão em limites.csv.

- **Base** usa 8 subpassos a 60 Hz, 30/6 iterações e 0,05 m/s. **Fino** usa 16, 60/12 e 0,025 m/s. Ambas as séries têm quina viva e borda cilíndrica sem arredondamento.
- **S** indica saturação do motor e **P** penetração acima de 0,001r. Um único ensaio inválido da grade basta para suspender a estimativa. As tentativas conservam o movimento observado.
- **μ = 0** não teve subida em nenhuma das seis buscas, até h/r = 0,000625. A menor falha corresponde a 0,053125, 0,1875 e 0,216875 mm para 85, 300 e 347 mm. A previsão é zero e o erro percentual fica vazio.

### Cilindro

| r (mm) | μ | h* (mm) | L / U (mm) | E(L) / E(U) (%) | Fino L / U (mm) | Fino E(L) / E(U) (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 85 | 0,3 | 3,585 | 3,719 / 3,779 | 3,74 / 5,40 | 3,659 / 3,719 | 2,07 / 3,74 |
| 85 | 0,4 | 6,079 | 6,229 / 6,289 | 2,46 / 3,44 | 6,169 / 6,229 | 1,47 / 2,46 |
| 85 | 0,6 | 12,113 | 12,352 / 12,418 | 1,97 / 2,52 | 12,219 / 12,285 | 0,87 / 1,42 |
| 85 | 0,8 | 18,626 | 18,926 / 18,992 | 1,61 / 1,97 | S | S |
| 85 | 1,0 | 24,896 | 25,168 / 25,234 | 1,09 / 1,36 | S+P | S+P |
| 85 | 1,2 | 30,584 | 30,879 / 30,945 | 0,96 / 1,18 | S | S |
| 300 | 0,3 | 12,652 | 12,703 / 12,914 | 0,40 / 2,07 | 12,703 / 12,914 | 0,40 / 2,07 |
| 300 | 0,4 | 21,457 | 21,562 / 21,773 | 0,49 / 1,47 | 21,562 / 21,773 | 0,49 / 1,47 |
| 300 | 0,6 | 42,752 | 42,891 / 43,125 | 0,32 / 0,87 | S | S |
| 300 | 0,8 | 65,739 | 65,859 / 66,094 | 0,18 / 0,54 | S | S |
| 300 | 1,0 | 87,868 | 88,125 / 88,359 | 0,29 / 0,56 | S+P | S+P |
| 300 | 1,2 | 107,945 | 108,281 / 108,516 | 0,31 / 0,53 | S+P | S+P |
| 347 | 0,3 | 14,634 | 14,693 / 14,937 | 0,40 / 2,07 | 14,693 / 14,937 | 0,40 / 2,07 |
| 347 | 0,4 | 24,819 | 24,941 / 25,185 | 0,49 / 1,47 | 24,697 / 24,941 | −0,49 / 0,49 |
| 347 | 0,6 | 49,450 | 49,610 / 49,881 | 0,32 / 0,87 | 49,339 / 49,610 | −0,22 / 0,32 |
| 347 | 0,8 | 76,039 | 76,177 / 76,448 | 0,18 / 0,54 | S | S |
| 347 | 1,0 | 101,634 | 101,931 / 102,202 | 0,29 / 0,56 | S | S |
| 347 | 1,2 | 124,856 | S+P | S+P | S | S |

### Esfera

| r (mm) | μ | h* (mm) | L / U (mm) | E(L) / E(U) (%) | Fino L / U (mm) | Fino E(L) / E(U) (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 85 | 0,3 | 3,585 | 3,719 / 3,779 | 3,74 / 5,40 | 3,659 / 3,719 | 2,07 / 3,74 |
| 85 | 0,4 | 6,079 | 6,289 / 6,348 | 3,44 / 4,42 | 6,169 / 6,229 | 1,47 / 2,46 |
| 85 | 0,6 | 12,113 | 12,352 / 12,418 | 1,97 / 2,52 | 12,219 / 12,285 | 0,87 / 1,42 |
| 85 | 0,8 | 18,626 | 18,926 / 18,992 | 1,61 / 1,97 | 18,727 / 18,793 | 0,54 / 0,90 |
| 85 | 1,0 | 24,896 | 25,234 / 25,301 | 1,36 / 1,63 | 25,035 / 25,102 | 0,56 / 0,83 |
| 85 | 1,2 | 30,584 | 30,945 / 31,012 | 1,18 / 1,40 | 30,746 / 30,812 | 0,53 / 0,75 |
| 300 | 0,3 | 12,652 | 12,703 / 12,914 | 0,40 / 2,07 | 12,703 / 12,914 | 0,40 / 2,07 |
| 300 | 0,4 | 21,457 | 21,562 / 21,773 | 0,49 / 1,47 | 21,352 / 21,562 | −0,49 / 0,49 |
| 300 | 0,6 | 42,752 | 42,891 / 43,125 | 0,32 / 0,87 | 42,656 / 42,891 | −0,22 / 0,32 |
| 300 | 0,8 | 65,739 | 65,859 / 66,094 | 0,18 / 0,54 | 65,859 / 66,094 | 0,18 / 0,54 |
| 300 | 1,0 | 87,868 | 88,125 / 88,359 | 0,29 / 0,56 | 87,891 / 88,125 | 0,03 / 0,29 |
| 300 | 1,2 | 107,945 | 108,281 / 108,516 | 0,31 / 0,53 | 108,047 / 108,281 | 0,09 / 0,31 |
| 347 | 0,3 | 14,634 | 14,693 / 14,937 | 0,40 / 2,07 | 14,693 / 14,937 | 0,40 / 2,07 |
| 347 | 0,4 | 24,819 | 24,941 / 25,185 | 0,49 / 1,47 | 24,697 / 24,941 | −0,49 / 0,49 |
| 347 | 0,6 | 49,450 | 49,610 / 49,881 | 0,32 / 0,87 | 49,339 / 49,610 | −0,22 / 0,32 |
| 347 | 0,8 | 76,039 | 76,177 / 76,448 | 0,18 / 0,54 | 76,177 / 76,448 | 0,18 / 0,54 |
| 347 | 1,0 | 101,634 | 101,931 / 102,202 | 0,29 / 0,56 | 101,660 / 101,931 | 0,03 / 0,29 |
| 347 | 1,2 | 124,856 | 124,974 / 125,245 | 0,09 / 0,31 | 124,974 / 125,245 | 0,09 / 0,31 |

## Sensibilidade e validade

A referência fechou 35 dos 36 intervalos com μ positivo. O refinamento fechou 26. Comparei L/r nas linhas com ambas as buscas válidas. Seis mudanças superaram 0,001, todas em r = 85 mm. No cilindro ocorreu em μ = 0,6 e na esfera em μ de 0,4 a 1,2. A tabela mostra também onde o intervalo refinado contém h*. Por exemplo, com 300 mm e μ = 0,6 na esfera, o erro refinado vai de −0,22 a +0,32 %. Não há excesso resolvido ali.

As séries individuais cobrem μ = 0,4 e 1 em todos os raios e formas. Estendi a grade quando a busca falhou, a distância de h* ao intervalo excedeu 0,001r ou o deslocamento de L foi maior que isso. A coluna final conta apenas pares válidos com a base.

| Série em limites.csv | Única alteração | Pares válidos | Mudanças de L maiores que 0,001r |
|---|---|---:|---:|
| sub4 / sub16 | 4 / 16 subpassos | 24 / 13 | 0 / 0 |
| vel10 / vel60 | 10 / 60 iterações de velocidade | 24 / 23 | 0 / 0 |
| pos2 / pos12 | 2 / 12 iterações de posição | 23 / 22 | 0 / 0 |
| lento / rapido | 0,025 / 0,10 m/s | 23 / 20 | 8 / 7 |
| borda | arredondamento de 5 mm no cilindro | 13 | 0 |
| arco | arredondamento de 5 mm na caixa | 11 | 10 |

Exemplo com esfera de 85 mm e μ = 1, usando as chaves lento, base, rapido e fino. L/r passou de 0,29453125 a 0,296875 e 0,29921875 ao dobrar a velocidade duas vezes. O resultado lento coincide com o fino. A série arco deu 0,3140625, mas muda a geometria do apoio. Nela a partida usa o centro da borda em (ρ,h−ρ) e o topo começa em z = ρ. Suspendi a comparação se a diferença vetorial das normais no plano excedesse 0,01 na partida. O maior desvio inicial nessa série foi 0,000542 ou menos (coluna desvio_normal de tentativas.csv). Nenhum erro percentual de quina viva foi atribuído a esse arco.

**Precisão e controles.** Nos pilotos, a folga padrão de 20 mm permitiu afundamento acima de 1 mm com raio de 85 mm. Mantive o critério físico de 0,001r e configurei a folga do solver em 0,0001r, precisão de distância em 0,00001r e tolerância relativa da profundidade em 10⁻⁸. A distância especulativa continuou em 20 mm e o cache de contatos ficou ativo. O banco usa o despacho de colisão do Jolt com esses parâmetros. Para contrastar os padrões com o ajuste na geometria final, use os dois comandos abaixo.

```bash
gdjolt/build/tools/wheel_probe --trial --height=0.0085 --slop=0.02 --tolerance=0.0001 --epa=0.0001
gdjolt/build/tools/wheel_probe --trial --height=0.0085
```

Com a geometria final, os dois comandos acima deram penetração máxima pelo perfil de 1,109 mm e 0,027 mm, respectivamente. Só o segundo passou no critério de 0,085 mm.

Em ambas as formas o motor avançou no plano e subiu 0,1r com μ = 1. Falhou em 0,5r e também em 0,25r sem atrito. A queda livre fechou o balanço linear. Em todas as tentativas a junta deu impulso linear zero. A massa de 0,75 kg, a inércia axial mr²/2, o peso a 9,81 m/s², a rampa de 0,5r/v e o teto de 2Wr são condições impostas. A velocidade de borda é alvo do motor. O CSV registra a velocidade angular final e o maior torque absoluto.

O centro precisa avançar 0,1r além do início do topo e manter apoio, com erro de altura de até 0,001r, por 0,1r/v. Queda ou recuo de 0,1r é falha. O prazo de 3r/v admite uma repetição de 6r/v. Das 327 buscas, 261 fecharam, 6 ficaram sem subida e 60 foram suspensas. Os motivos registrados foram saturação em 26, salto em 15, penetração em 10 e ambas as condições de saturação e penetração em 9. Não converti essas buscas em falhas de tração. As duas varreduras em pastas distintas deram CSV idênticos por `cmp`. O modo unitário repetiu os valores físicos da ponta L em ambas as formas para r = 85 mm e μ = 1.

### Quanto atrito a quina forneceu?

Usei os oito primeiros subpassos de L e U, suas repetições, vizinhos e controles. No registro de contato, x, y e z são o primeiro ponto na caixa. A normal aponta para a roda. Quando há dois pontos, a análise é da resultante na normal comum. A coluna `projecao` requer uma normal, |nx| inferior a 0,01, guia nula e Jn acima de 0,0001 WΔt. Exigi também `valida=1`. Nas duas execuções de L e U, 28 das 8.384 amostras não atenderam ao filtro de projeção. As repetições reproduziram todos os campos físicos.

Para cada forma, estes são máximos adimensionais em `contatos.csv`. Na queda livre usei |J|/(WΔt). Para o restante usei (|Jt|−μJn)/(WΔt) na normal do solver, e na última coluna o módulo da variação do resíduo ao usar a normal do perfil. As pontas incluem todas as séries com L e U válidos. J veio da diferença de velocidades do centro, descontada a gravidade, sem usar correção de posição como velocidade.

| Forma | Queda livre | μ = 0 | Resíduo em L e U | Mudança de normal em L e U |
|---|---:|---:|---:|---:|
| Cilindro | 3,79 × 10⁻⁷ | 5,65 × 10⁻⁷ | 2,52 × 10⁻⁷ | 0,002003 |
| Esfera | 3,79 × 10⁻⁷ | 3,37 × 10⁻⁷ | 1,46 × 10⁻⁷ | 0,001401 |

A normal geométrica varia durante o passo e pode divergir da normal de contato reutilizada. A mudança de projeção supera o pequeno resíduo observado. A evidência permite rejeitar a leitura de que a altura excedente por si só demonstra atrito extra. Para avançar, medir impulsos individuais no solver, repetir a velocidades ainda menores e instrumentar as forças entre eixos no carro.

## Rover sobre solo intacto

Os comandos abaixo produzem os blocos de [rampas.csv](rampas.csv) e [solo.csv](solo.csv). Mantive um só cabeçalho em cada arquivo. A coluna command da rampa refaz um grau, a da célula refaz os nove pares daquela malha. Os textos antigos de celula nas duas malhas e rampa lunar de 0° e 30° com 8 subpassos passaram em diff contra o executável anterior.

```bash
for modo in rampa chegada; do
  v=0.1
  if [ "$modo" = chegada ]; then v=0.2; fi
  for g in 1.62 9.81; do
    for n in 8 16; do
      gdjolt/build/tools/rover_probe "$modo" --gravity="$g" --speed="$v" --substeps="$n" --cell=0.01 --faixa=0,30,1 --csv
    done
  done
done
gdjolt/build/tools/rover_probe celula --cell=0.01 --csv
gdjolt/build/tools/rover_probe celula --cell=0.005 --csv
```

O diferencial ficou ligado. Na partida com a gravidade inclinada, foram 3 s de acomodação, 10 s freado, 5 s com tração e 10 s avaliados. Na chegada, gravidade vertical sobre Ramp de semente 7, espera de 1 s e 40 s de tração. Medi vz na primeira passagem do centro em z = 1,5 m. Exigi todas as rodas em 2,5 < z < 11 m durante os últimos 10 s da chegada. A patinação indicada é 1 − Δz/(10v), aparente na direção z, sem corrigir pela inclinação.

Cada linha resume as chaves modo, gravidade e grau de rampas.csv, com a dupla 8 / 16 subpassos. O avanço é o da última janela no maior grau aprovado. O resultado não mudou ao exigir mais de 5, 10 ou 20 mm e avanço nas duas metades. Não houve lacunas até o maior grau aprovado.

| Modo | g (m/s²) | Até | Próximo grau | Avanço (m) | Entrada (m/s) |
|---|---:|---:|---|---:|---:|
| rampa | 1,62 | 17° | 18° falhou | 0,316 / 0,310 | — |
| rampa | 9,81 | 13° | 14° falhou | 0,619 / 0,616 | — |
| chegada | 1,62 | 22° | 23° sem tempo | 0,234 / 0,237 | 0,164 / 0,164 |
| chegada | 9,81 | 21° | 22° sem tempo | 0,145 / 0,242 | 0,173 / 0,173 |

Em todos os graus superiores da chegada, pelo menos uma traseira ainda estava na transição ao começar a janela. São limites inferiores. Convém estender a aproximação e observar a posição das traseiras. Alvo, histórico de compactação e geometria também mudaram entre os protocolos.

## Grade menos integral

A roda percorreu a pista a 0,05 m/s com Δt = 1/480 s. Cada linha cruza as duas células para o mesmo afundamento e patinação de solo.csv. A integral foi idêntica nas duas resoluções. As colunas duplas seguem a ordem 10 / 5 mm. Para W e DP a 20 e 60 % de patinação, o erro assinado é 100(grade/integral − 1). A 5 % reporto DP em N devido ao sinal.

| Fundo (mm) | Patinação | Erro W (%) | Erro DP (%) | DP grade (N) | DP integral (N) | ΔDP (N) |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 5 % | −0,04 / −0,03 | — | −0,170 / −0,160 | −0,143 | −0,027 / −0,017 |
| 4 | 20 % | −0,13 / −0,06 | −23,05 / −9,52 | +0,298 / +0,351 | +0,388 | −0,089 / −0,037 |
| 4 | 60 % | −0,28 / −0,12 | −9,64 / −4,30 | +1,278 / +1,354 | +1,414 | −0,136 / −0,061 |
| 8 | 5 % | −0,08 / −0,06 | — | −0,475 / −0,439 | −0,369 | −0,106 / −0,070 |
| 8 | 20 % | −0,23 / −0,10 | −17,89 / −7,76 | +1,179 / +1,324 | +1,435 | −0,257 / −0,111 |
| 8 | 60 % | −0,35 / −0,16 | −6,81 / −3,11 | +4,230 / +4,398 | +4,539 | −0,309 / −0,141 |
| 16 | 5 % | −0,18 / −0,14 | — | −0,271 / −0,164 | +0,146 | −0,417 / −0,310 |
| 16 | 20 % | −0,37 / −0,17 | −12,95 / −6,20 | +4,989 / +5,376 | +5,731 | −0,742 / −0,355 |
| 16 | 60 % | −0,46 / −0,21 | −5,00 / −2,30 | +13,324 / +13,703 | +14,026 | −0,702 / −0,323 |

A magnitude do erro de W, DP e T diminuiu nos nove pares, sem exceção. Em 16 mm e 5 %, a grade continuou prevendo força para trás enquanto a integral previa força para a frente. O maior erro de carga ocorreu com 16 mm e 60 %, e o maior erro relativo da tração positiva a 20 ou 60 % ocorreu com 4 mm e 20 %. Dois espaçamentos não estabelecem uma ordem de convergência. As medidas caracterizam o modelo, com torque e geometria estimados, sem calibração de um rover real.
