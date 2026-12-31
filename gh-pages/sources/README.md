# sources/

HTMLs originais que o Heitor anexa (dossiês e roadmaps) antes de serem portados
pra componentes React do site. Ficam aqui só como referência/arquivo — **não são
publicados** (estão fora de `docs/`, `src/` e `static/`).

| Arquivo | Virou |
| --- | --- |
| `dossie-dinamica-veicular-godot.html` | `docs/notas/dossie-godot.mdx` (componente `DossieGodot`) |
| `roadmap-preparacao-reuniao.html` | `docs/roadmaps/semana-2026-07-06.mdx` (componente `RoadmapReuniao`) |
| `roadmap-base-godot-semana.html` | `docs/roadmaps/semana-2026-07-13.mdx` (componente `RoadmapBaseGodot`) |
| `roadmap-rover-raycast-semana.html` | `docs/roadmaps/semana-2026-07-20.mdx` (componente `RoadmapRoverRaycast`) |
| `roadmap-multicorpo-semana.html` | `docs/roadmaps/semana-2026-07-27.mdx` (componente `RoadmapMulticorpo`) |
| `roadmap-jolt-sample-semana.html` | `docs/roadmaps/semana-2026-08-10.mdx` (componente `RoadmapJoltSample`) |

As imagens de evidência (screenshots) usadas por um componente ficam co-locadas
com ele — ex.: as do dossiê em `src/components/DossieGodot/img/`.

## Docs de aprendizado em Markdown

Nem toda fonte é HTML: as sessões de estudo da quinzena de multicorpo foram
escritas direto em Markdown (um arquivo por sessão) e depois consolidadas num
único componente.

| Pasta / arquivos | Virou |
| --- | --- |
| `quinzena-multicorpo/dia-01..dia-04.md` | `docs/multicorpo/constraints-e-jolt.mdx` (componente `DossieMulticorpo`) |
| `semana-jolt-sample/anotacoes-dias-1-3.md` | `docs/multicorpo/jolt-vs-godot.mdx` (componente `DossieJoltGodot`) |

> As datas no frontmatter desses `.md` são as do plano original (um dia por
> arquivo). Na doc publicada elas foram redistribuídas nos intervalos reais da
> quinzena de 27/jul a 10/ago.

> As anotações da semana do sample do Jolt (`semana-jolt-sample/`) cobrem só os
> **três primeiros dias** (10 a 12/ago, pontos 1 e 2 da reunião). A faixa B do
> roadmap — GDExtension e o paralelo com o GDChrono — foi executada em 5/set e
> está em `docs/multicorpo/ponte-gdextension.mdx`.

## Docs de fundamentos (sem HTML original)

As docs técnicas de **powertrain/torque** e **suspensão** não vêm de um HTML
pronto: o conteúdo foi destilado do estudo do livro **Gillespie —
_Fundamentals of Vehicle Dynamics_ (SAE)** feito via NotebookLM, e escrito
direto como componente React visual-first.

| Componente | Virou | Origem |
| --- | --- | --- |
| `DossiePowertrain` | `docs/powertrain/visao-geral.mdx` | estudo Gillespie (NotebookLM) |
| `DossieSuspensao` | `docs/suspensao/visao-geral.mdx` | estudo Gillespie (NotebookLM) |
| `DossieVehicleConstraint` | `docs/multicorpo/vehicleconstraint-por-dentro.mdx` | leitura do código-fonte do Jolt (`jrouwe/JoltPhysics`, commit `2e28006e`, pasta `Jolt/Physics/Vehicle/`) |
| `DossiePonteGDExtension` | `docs/multicorpo/ponte-gdextension.mdx` | o código em `gdjolt/` (raiz do repositório) e os números medidos nas verificações headless |
| `DossieGdChrono` | `docs/multicorpo/gdchrono-comparado.mdx` | leitura do repositório `InteractiveDynamics/GdChrono` (commit `fde5589`) |
| `DossieRockerArticulado` | `docs/multicorpo/rocker-articulado.mdx` | execuções do banco de ensaio em `gdjolt/tools/vehicle_probe.cpp` |
| `DossieRockerBogie` | `docs/multicorpo/rocker-bogie.mdx` | varredura do banco de ensaio (`vehicle_probe --sweep`) e a cena `gdjolt/demo/comparativo.tscn` |

Esses componentes renderizam sob `.dossie .tecnica` — reaproveitam a assinatura
do dossiê (`dossie.css`) e as peças de fluxo/régua/barras de `tecnica.css`.

O `DossieVehicleConstraint` também não tem fonte em arquivo: nasceu de uma sessão
de leitura direta do código do Jolt clonado em `~/Projects/JoltPhysics`. As
citações de `arquivo:linha` na doc valem para o commit registrado na tabela — ao
atualizar o clone, reconferir antes de editar o texto.

O `DossiePonteGDExtension` também não tem fonte em arquivo: a origem é o código
que está versionado em `gdjolt/` na raiz do repositório, e **todos os números da
doc vieram de execução real** — o `vehicle_probe` no terminal e os dois scripts
de verificação headless (`gdjolt/demo/verify.gd` e `verify_vehicle.gd`). Ao
mexer no `gdjolt/`, rodar os dois de novo antes de editar as tabelas.

Essa mesma entrada tem três fontes externas ao repositório:

- **vídeo** — `youtu.be/s3Q-pGynNzY`, o veículo sendo dirigido na cena de demo
  (gravado pelo Heitor, embutido por iframe no bloco 05).
- **print** — `static/img/gdjolt-demo-tree.png`, a árvore de nós do projeto de
  demo no editor. É a confirmação visual do que os testes headless só conseguiam
  afirmar por `ClassDB`.
- **GdChrono** — `github.com/InteractiveDynamics/GdChrono`, a GDExtension do
  professor. O bloco 07 compara arquitetura com ela; as afirmações vêm da leitura
  de `Chrono/ChWorld.{h,cpp}`, `Godot/ChManager.{h,cpp}`, `Godot/ChVisualNode.h`
  e do `CMakeLists.txt` no commit `fde5589`.

O `DossieGdChrono` nasceu de uma sessão de leitura do repositório do professor,
clonado num diretório temporário — **não** há cópia dele neste repositório. As
citações de arquivo valem para o commit `fde5589`; ao reler uma versão mais nova,
reconferir antes de editar as afirmações, em especial o passo de `DoStepDynamics`
e os parâmetros do `SCMTerrain`.

O `DossieRockerArticulado` é a primeira entrada da frente cujas tabelas são
**medição e não leitura**. Todos os números vieram de rodar
`gdjolt/build/tools/vehicle_probe` — a comparação de inclinação, a varredura de
altura de degrau e a curva de convergência do solver. Para reproduzir:

```bash
cd gdjolt
./tools/build_probe.sh
./build/tools/vehicle_probe --quiet --substeps=4          # a comparação
./build/tools/vehicle_probe --rig=lumped --step-height=0.50   # a batota do raycast
for c in "--vsteps=10 --psteps=2" "--substeps=4" "--substeps=8"; do \
  ./build/tools/vehicle_probe --rig=rocker --quiet $c | tail -1; done
```

Ao mexer em `src/rocker_rig.h`, rodar de novo antes de editar as tabelas da doc —
a montagem é compartilhada com o nó do Godot, então mudanças ali mexem nos dois.

O `DossieRockerBogie` segue o mesmo regime. A varredura de degrau das três
montagens e o custo por quadro saem de:

```bash
cd gdjolt
./build/tools/vehicle_probe --sweep --substeps=4      # a tabela principal
./build/tools/vehicle_probe --sweep --substeps=8      # a checagem de que não é o solver
./build/tools/vehicle_probe --rig=all --substeps=4 --quiet   # custo por quadro
```

Os vídeos saem de `gdjolt/demo/comparativo.tscn` com `--record=DIR` (ver o
cabeçalho de `comparativo.gd`).

O `DossieRaioCilindro` (o teste do shapecast) sai do modo `--testers` do banco
e da cena `gdjolt/demo/testadores.tscn`, que usa a propriedade
`collision_tester` do `JoltVehicle`:

```bash
cd gdjolt
./build/tools/vehicle_probe --testers --substeps=4    # a tabela
./build/tools/vehicle_probe --testers --substeps=8    # a checagem de que não é o solver
./build/tools/vehicle_probe --testers --substeps=4 --susp-lift=0.4   # seção 04: não é o ponto de partida
./build/tools/vehicle_probe --testers --substeps=4 --susp-min=0.1    # seção 04: não é o batente
./build/tools/vehicle_probe --rig=lumped --tester=cilindro --step-height=0.40 --steps=720 --substeps=4
cd demo && godot --path . --fixed-fps 60 testadores.tscn -- --step=0.40 --cam=0 --secs=13 --record=/tmp/q
```

O `DossieRodaComMola` (o carro com rodas de verdade e mola) sai de
`gdjolt/src/car_rig.h`, do `--rig=carro` do banco e da pista "Mola" da cena
`gdjolt/demo/testadores.tscn`. Desde 3/nov o lumped segura 1,5 m/s de verdade
(freio corrigido): as tabelas de antes dessa data nas outras entradas ficaram
como foram medidas, com nota de correção.

```bash
cd gdjolt
./build/tools/vehicle_probe --rig=carro --step-height=0 --steps=180 --substeps=4   # seção 01: a mola parada afunda 0,110 m
./build/tools/vehicle_probe --rig=lumped --step-height=0 --steps=60 --substeps=4   # seção 01: o lumped afunda 0,137 m
./build/tools/vehicle_probe --testers --substeps=8    # seção 02: a tabela (o pulo só converge com 8)
./build/tools/vehicle_probe --testers --substeps=4    # seção 02: a checagem de penetração e inclinação
./build/tools/vehicle_probe --sweep --substeps=4      # seção 03: μ = 1
./build/tools/vehicle_probe --sweep --substeps=8
./build/tools/vehicle_probe --sweep --substeps=4 --friction=0.7   # seção 03: μ = 0,7
./build/tools/vehicle_probe --sweep --substeps=8 --friction=0.7
./build/tools/vehicle_probe --rig=carro --step-height=0.30 --steps=720 --substeps=4 --friction=0.5   # μ = 0,5 não sobe
cd demo && godot --path . --fixed-fps 60 testadores.tscn -- --step=0.20 --cam=3 --secs=11 --record=/tmp/q
```

A compressão máxima da seção 03 (batente a partir de 0,40 m) saiu de uma cópia
temporária do banco que imprime a telemetria em todo passo, não a cada 30.

**Correção de 29/dez, quina viva.** As tabelas de degrau do `DossieRodaComMola`, do
`DossieBuggy` e do `DossieLua` agora saem de um script só, que roda os comandos
destas três seções com `--edge-radius=0` e grava o comando de cada linha em
`gdjolt/results/quina-viva/medidas.csv`. Os comandos como estão nas seções, sem a
opção, dão os números antigos. Não refeito: a compressão máxima da mola.

```bash
cd gdjolt
JOLT_ROOT=build/abi bash tools/build_probe.sh vehicle_probe
python3 tools/quina_viva.py --tabelas
```

## Um buggy de verdade (`DossieBuggy` → `docs/multicorpo/buggy.mdx`)

Sem HTML de origem: escrito direto no componente. Modelo "Buggy_2" by Rzyas
(CC-BY-4.0), preparado por `gdjolt/tools/prep_buggy.py` no Blender (rodas separadas,
escala × 0,5) em `gdjolt/demo/buggy/`. Tabelas, de `gdjolt/`:

```bash
./build/tools/vehicle_probe --sweep --substeps=4
./build/tools/vehicle_probe --sweep --substeps=8
./build/tools/vehicle_probe --sweep --substeps=4 --friction=0.7
./build/tools/vehicle_probe --sweep --substeps=8 --friction=0.7
./build/tools/vehicle_probe --testers --substeps=8   # penetração e pulo
~/Downloads/Godot_v4.7-stable_linux.x86_64 --headless --path demo --script verify_buggy.gd
```

Vídeos (`DnyAb5_VQ9Q` geral 0,20 m · `YqZ-MB2eRaI` lateral 0,30 m), de `gdjolt/demo`:

```bash
godot --path . --fixed-fps 60 buggy.tscn -- --step=0.20 --cam=0 --secs=11 --record=<dir>
godot --path . --fixed-fps 60 buggy.tscn -- --step=0.30 --cam=2 --secs=11 --record=<dir>
```


Correção de 15/dez no `DossieRockerBogie` e no `DossieRodaComMola` (0,50 m é a
caixa do chassi), de `gdjolt/`:

```bash
./build/tools/vehicle_probe --rig=rocker --step-height=0.50 --steps=720 --substeps=4
./build/tools/vehicle_probe --rig=bogie --step-height=0.50 --steps=720 --substeps=4
./build/tools/vehicle_probe --rig=bogie --step-height=0.45 --steps=720 --substeps=4
```

Teste de controle da inclinação do buggy (`DossieBuggy`, fim da seção 03), de
`gdjolt/`. Cada linha com `--substeps=4` e de novo com `--substeps=8`:

```bash
# só a caixa do colisor muda (comprimento,largura totais)
./build/tools/vehicle_probe --rig=carro --quiet --car-box=3.38,1.38
./build/tools/vehicle_probe --rig=buggy --quiet --car-box=4.0,1.8
# uma medida de roda por vez, caixa fixa no carro-caixa
./build/tools/vehicle_probe --rig=carro --quiet --car-box=4.0,1.8 --car-radius=0.347
./build/tools/vehicle_probe --rig=carro --quiet --car-box=4.0,1.8 --car-axle=1.086
./build/tools/vehicle_probe --rig=carro --quiet --car-box=4.0,1.8 --car-track=0.709
```

Teto real do bogie (`DossieRockerBogie`, atualização de 15/dez): a caixa do
chassi sobe 0,5 m e o centro de massa fica no lugar.

```bash
./build/tools/vehicle_probe --sweep --box-lift=0.5 --sweep-max=90 --substeps=4
./build/tools/vehicle_probe --sweep --box-lift=0.5 --sweep-max=90 --substeps=8
./build/tools/vehicle_probe --rig=bogie --step-height=0.55 --steps=1440 --substeps=4 --box-lift=0.5
./build/tools/vehicle_probe --rig=rocker --step-height=0.35 --steps=1440 --substeps=4 --box-lift=0.5
```

## O carro na Lua (`DossieLua` → `docs/multicorpo/lua.mdx`)

Sem HTML de origem: escrito direto no componente. De `gdjolt/`, cada varredura
com `--substeps=4` e de novo com `--substeps=8`:

```bash
# 01 · gravidade (o motor de sempre)
./build/tools/vehicle_probe --sweep --gravity=9.81
./build/tools/vehicle_probe --sweep --gravity=1.62
./build/tools/vehicle_probe --sweep --gravity=1.62 --friction=0.7   # e com 9.81
# 02 · motor DC (T = 2200, 1100, 550 na Terra; 550, 183, 92 na Lua)
./build/tools/vehicle_probe --sweep --motor-torque=550 --motor-free=3.0 [--gravity=1.62]
# 03 · patinação (coluna "slip méd" do resumo), h = 0, 0.20 e 0.30
./build/tools/vehicle_probe --rig=all --quiet --steps=720 --step-height=0.20 --gravity=1.62
# 04 · validação: conta de papel × banco devagar
python3 tools/degrau_quasiestatico.py
./build/tools/vehicle_probe --sweep --rig=carro,buggy --speed=0.1 --steps=7200 \
    --friction=0.4 --sweep-min=5 --sweep-max=11 --sweep-inc=1
./build/tools/vehicle_probe --rig=carro --friction=0.4 --speed=0.05 --steps=14400 --step-height=0.08 --quiet
```

Gravidade no Godot: a propriedade `gravity` dos nós `JoltCar`, `JoltRocker` e
`JoltVehicle` (afundamento parado do carro: 10,9 cm em 9,81 e 1,8 cm em 1,62).

## Um rover num chão que afunda (`DossiePragyan` → `docs/multicorpo/pragyan.mdx`)

Sem HTML de origem: escrito direto no componente. Modelo do Pragyan (OmniLRS, BSD
3-Clause) preparado por `gdjolt/tools/prep_rover.py`. De `gdjolt/`, com
`--substeps=8` e de novo com `--substeps=16`:

```bash
./tools/build_probe.sh rover_probe
./build/tools/rover_probe celula                 # e com --cell=0.005
./build/tools/rover_probe parado                 # e com --gravity=9.81, --no-diff
./build/tools/rover_probe rampa --faixa=0,20,5   # e 16,19,1; na Terra, 12,15,1
./build/tools/rover_probe degrau                 # e com --gravity=9.81
godot --headless --path demo --fixed-fps 60 --script ensaio_rampa.gd -- 22 0.2 8 1.62
godot --headless --path demo --fixed-fps 60 --script verify_rover.gd   # campo de pedras
```

Os vídeos do componente são trechos de 16 a 18 s (1280 px) das gravações de `lua.tscn`.

## Que rover sobe mais? (`DossieExplorador` → `docs/multicorpo/explorador-rover.mdx`)

Sem HTML de origem: escrito direto no componente. As tabelas de resultado e os
gráficos **não são digitados**: saem de `resumo.json` e `img/*.svg`, escritos por
`graficos.py`. De `gdjolt/`:

```bash
python3 tools/explorador/varrer.py                  # simula o que falta; retoma se parar
python3 tools/explorador/varrer.py --limite-min 8   # o mesmo, em lotes de 8 min
python3 tools/explorador/graficos.py                # análise, resumo e gráficos, sem simular
python3 -m unittest discover tools/explorador/testes
```

As tabelas ficam em `gdjolt/tools/explorador/dados/*.csv`. O cache das simulações
fica em `gdjolt/build/explorador/`, fora do git: sem ele, a varredura recomeça.

## O nosso solo bate com ensaios? (`DossieValidacaoSolo` → `docs/multicorpo/validacao-solo.mdx`)

Sem HTML de origem: escrito direto no componente. Os números e os gráficos saem de
`resumo.json`, escrito por `gdjolt/tools/validacao_solo/refazer.py`. De `gdjolt/`:

```bash
JOLT_ROOT=build/abi bash tools/build_probe.sh rover_probe
python3 tools/validacao_solo/refazer.py
python3 -m unittest discover -s tools/validacao_solo/testes
```

Os pontos dos ensaios estão em `dados/ensaios.csv`. Para lê-los de novo das figuras,
`ler_figuras.py` pede os PDFs, que não entram no repositório (link e sha256 em
`dados/fontes.json`).

## Do carro ao rover, na Lua (`RoadmapRoverLunar` → `docs/roadmaps/semana-2026-12-16.mdx`)

Sem roadmap de origem: registro escrito em 23/dez, depois da semana feita.

## Cena 3D do site (`src/cena/`)

`malha.json` é a malha do rover de `gdjolt/demo/rover/`, com posições em int16
(× 0,8 / 32767 m) e normais em int8, em base64. A licença vai publicada em
`static/rover/LICENCA.txt`.
