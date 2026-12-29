# gdjolt — a ponte C++ entre o Godot e o Jolt

Faixa B do roadmap [10 ago – 7 set](../gh-pages/docs/roadmaps/semana-2026-08-10.mdx).

A frente de dinâmica multicorpo chegou a uma conclusão documentada: o
`VehicleBody3D` do Godot **não** é a `VehicleConstraint` do Jolt, e o módulo Jolt
embutido no motor não expõe nem ela, nem os `VehicleCollisionTester`, nem os
controllers. Este diretório é o caminho que contorna isso — uma **GDExtension**
que roda um `PhysicsSystem` do Jolt **próprio**, compilado aqui, em vez de tentar
alcançar o do motor.

O Godot vira renderizador e input. Quem simula é o Jolt.

## O que tem aqui

| Caminho | O que é |
| --- | --- |
| `src/jolt_probe.{h,cpp}` | Nó sem física nenhuma. Prova que a ponte carrega e que o Godot chama o nosso C++ a cada passo |
| `src/jolt_vehicle.{h,cpp}` | `VehicleConstraint` de quatro rodas — **um corpo só**, modelo *lumped*. Degrau e tração nas quatro opcionais, para a cena comparativa |
| `src/jolt_rocker.{h,cpp}` | A plataforma **articulada**: rocker de 4 rodas (7 corpos, 6 juntas) ou, com `bogie = true`, rocker-bogie de 6 (11 corpos, 10 juntas) |
| `src/rocker_rig.h` | As duas montagens articuladas, compartilhadas entre o nó do Godot e o banco de ensaio |
| `src/jolt_car.{h,cpp}` | O **carro com rodas de verdade**: chassi + 4 rodas que são corpos, presas por `SixDOFConstraint` com mola no curso vertical (5 corpos, 4 juntas) |
| `src/car_rig.h` | A montagem do carro, compartilhada entre o nó do Godot e o banco de ensaio |
| `src/jolt_layers.h` | Camadas de colisão e filtros |
| `src/jolt_runtime.h` | Contagem de uso do `RegisterTypes` do Jolt, que é global do processo |
| `tools/vehicle_probe.cpp` | Banco de ensaio **sem o Godot no caminho**: monta as três plataformas e submete todas à mesma manobra |
| `demo/` | Projeto Godot: `main.tscn` (veículo), `rocker.tscn` (plataforma articulada) `comparativo.tscn` (as três lado a lado, com placar e gravação de vídeo) e `testadores.tscn` (a mesma `VehicleConstraint` com raio e com cilindro, propriedade `collision_tester`, e o carro com mola) |

## Como compilar

Pré-requisitos: `scons`, `cmake`, `g++`. Os dois primeiros podem vir do `pipx`
(`pipx install scons cmake`) — não precisa de root.

```bash
# 1 · a biblioteca do Jolt (estática, com PIC porque vai entrar num .so)
cmake -S ~/Projects/JoltPhysics/Build -B build/jolt \
      -DCMAKE_BUILD_TYPE=Distribution \
      -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
      -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
      -DINTERPROCEDURAL_OPTIMIZATION=OFF \
      -DENABLE_ALL_WARNINGS=OFF -DENABLE_INSTALL=OFF
cmake --build build/jolt --target Jolt -j"$(nproc)"

# 2 · o programa de teste, sem Godot
./tools/build_probe.sh && ./build/tools/vehicle_probe

# 3 · os bindings do Godot
git clone --depth 1 https://github.com/godotengine/godot-cpp.git
(cd godot-cpp && scons platform=linux target=template_debug api_version=4.7 -j"$(nproc)")

# 4 · a extensão
scons platform=linux target=template_debug -j"$(nproc)"
```

## Verificação sem interface gráfica

```bash
GODOT=~/Downloads/Godot_v4.7-stable_linux.x86_64
$GODOT --headless --path demo --script verify.gd          # a ponte
$GODOT --headless --path demo --script verify_vehicle.gd  # a física lumped
$GODOT --headless --path demo --script verify_rocker.gd   # a plataforma articulada
$GODOT --headless --path demo --script verify_car.gd      # o carro com mola
```

## O banco de ensaio

```bash
./build/tools/vehicle_probe                    # as duas plataformas, degrau de 0,20 m
./build/tools/vehicle_probe --rig=rocker       # só a articulada, com detalhe
./build/tools/vehicle_probe --substeps=4       # sub-passos por quadro
./build/tools/vehicle_probe --vsteps=30 --psteps=6   # iterações do solver
./build/tools/vehicle_probe --step-height=0.30 --quiet
./build/tools/vehicle_probe --rig=bogie        # o rocker-bogie de seis rodas
./build/tools/vehicle_probe --rig=carro        # o carro com rodas de verdade e mola
./build/tools/vehicle_probe --rig=all          # as quatro: lumped, rocker, bogie e carro
./build/tools/vehicle_probe --sweep --substeps=4 --edge-radius=0   # degrau de 0,10 a 0,50 m nas cinco
./build/tools/vehicle_probe --sweep --substeps=4 --edge-radius=0 --friction=0.7   # o mesmo, com menos atrito
./build/tools/vehicle_probe --testers --substeps=8 --edge-radius=0 # raio × esfera × cilindro na VehicleConstraint
python3 tools/quina_viva.py                    # todos os degraus do carro e do buggy; retoma se parar
```

**Use `--edge-radius=0` em todo ensaio de degrau.** Sem a opção, o Jolt arredonda a
aresta com até 50 mm e as montagens sobem mais do que deveriam: com atrito 0,7, o
carro sobe 0,30 m em vez de 0,26 a 0,28 m, e o buggy 0,38 em vez de 0,32 a 0,33 m.
Os números estão em [results/quina-viva](results/quina-viva/README.md). O degrau da
cena do Godot ainda nasce arredondado. O `--threads=0` acelera a varredura sem mudar
o resultado, mas não serve para medir µs por quadro.

O `--testers` compara os três testadores de colisão da `VehicleConstraint` com
as montagens articuladas, medindo quanto a roda dianteira se sobrepõe ao degrau
(penetração, no perfil lateral) e a maior velocidade vertical dela (o "pulo"
quando o raio encontra o topo).

Para olhar um testador sozinho, passo a passo, e mexer na geometria da
suspensão do lumped:

```bash
./build/tools/vehicle_probe --rig=lumped --tester=cilindro --step-height=0.40 --steps=720 --substeps=4
./build/tools/vehicle_probe --testers --substeps=4 --susp-lift=0.4   # varredura começa 40 cm mais alto
./build/tools/vehicle_probe --testers --substeps=4 --susp-min=0.1    # batente de compressão mais curto
```

"Subiu" quer dizer que a **roda traseira** passou da face do degrau. A varredura
dá 12 s de manobra e imprime o tempo de travessia: o que passar dos ~5,1 s de
andar livre é tempo brigando com a face.

**Use `--substeps=4`.** Com o padrão do Jolt (1 sub-passo, 10 iterações de
velocidade), a razão de massa da plataforma articulada — chassi de 1200 kg
pendurado em braços de 50 kg — deixa o solver **12 cm abaixo** da altura
geométrica correta. Não é física: é o solver não convergindo. A partir de 4
sub-passos o resultado para de mudar.

| configuração | altura final | incl. máx | µs/quadro (mediana) |
| --- | --- | --- | --- |
| 10 vel / 2 pos (padrão) | 0,727 | 1,09° | 103 |
| 30 vel / 6 pos | 0,828 | 0,12° | 132 |
| 60 vel / 12 pos | 0,843 | 0,49° | 172 |
| **4 sub-passos** | **0,850** | **0,10°** | **335** |
| 8 sub-passos | 0,850 | 0,24° | 673 |

A altura geometricamente correta é 0,850. Todas as configurações cabem
folgadamente nos 16 700 µs de um quadro a 60 Hz.

## A cena comparativa e os vídeos

`demo/comparativo.tscn` põe as três montagens lado a lado, cada uma no seu
próprio `PhysicsSystem`, com piloto automático e a manobra do banco de ensaio.
As opções e as teclas estão no cabeçalho de `demo/comparativo.gd`. O
`demo/testadores.tscn` usa o mesmo script e as mesmas opções, com duas pistas: o
raio e o cilindro.

```bash
$GODOT --path demo comparativo.tscn -- --step=0.40              # interativa
$GODOT --headless --path demo comparativo.tscn -- --step=0.40 --auto   # só o placar
$GODOT --path demo --fixed-fps 60 comparativo.tscn -- --step=0.40 --cam=0 --secs=13 --record=/tmp/q
ffmpeg -framerate 60 -i /tmp/q/%05d.png -c:v libx264 -crf 20 -pix_fmt yuv420p video.mp4
```

O `--record` grava de um `SubViewport` de 1280×720, e não da janela. Com o
Hyprland a janela nasce do tamanho que o mosaico quiser, e o `--write-movie` do
Godot perdia o HUD.

## A armadilha que custou caro: paridade de ABI

O Jolt muda o **layout das structs** conforme os defines com que foi compilado
(`JPH_OBJECT_STREAM`, `JPH_DOUBLE_PRECISION`, `JPH_PROFILE_ENABLED`, e `NDEBUG`,
que decide se os asserts existem) e conforme as instruções SIMD habilitadas
(`-mavx2`, `-mfma`, ...). Se a `libJolt.a` e o código que a inclui divergirem,
**o link passa e o programa quebra em runtime**, sem mensagem útil — ou, no caso
mais gentil, dá `undefined reference to JPH::AssertFailed`.

Por isso nem o `SConstruct` nem o `tools/build_probe.sh` digitam esses flags:
os dois **leem** o `build/jolt/compile_commands.json` gerado pelo próprio CMake
ao compilar a lib. Se o build do Jolt for reconfigurado, os dois acompanham
sozinhos.

## Nota sobre a versão

O `godot-cpp` **não tem branch `4.7`** — as branches vão até `4.5`, mais
`master`. O que resolve é que o `master` já embute `extension_api-4-7.json`, e
`api_version=4.7` seleciona esse arquivo. Foi conferido que ele bate exatamente
com o `--dump-extension-api` do binário 4.7 instalado nesta máquina (mesmo
`version_full_name`, mesmo conjunto de classes).

## O rover lunar (Pragyan)

`JoltRover` é o Pragyan (Chandrayaan-3): 12 corpos e 13 juntas, rocker-bogie com
barra diferencial, sobre **solo deformável**. Não usa o chão rígido: cada célula
de 1 cm responde com Bekker (pressão) e Janosi (cisalhamento) e guarda o sulco.

```bash
cd gdjolt
G=~/Downloads/Godot_v4.7-stable_linux.x86_64
$G --path demo --import                 # só na primeira vez
$G --path demo lua.tscn                 # dirigir
$G --path demo lua.tscn -- --terreno=rampa --rampa=15 --g=9.81
$G --headless --path demo --fixed-fps 60 --script verify_rover.gd
```

W/S anda, A/D gira, Shift 3×, C câmera, T terreno (relevo, rampa, pedras, plano),
G Lua/Terra, `[` `]` inclinação da rampa, R volta, H esconde o texto.

| Arquivo | O quê |
|---|---|
| `src/lunar_soil.h` | o solo; também usado pelo banco |
| `src/rover_rig.h` | a montagem e as medidas, com a fonte de cada uma |
| `src/lunar_terrain.h` | crateras e pedras sintéticas |
| `tools/rover_probe.cpp` | banco: `celula`, `parado`, `rampa`, `chegada`, `degrau`, `detalhe` |
| `tools/prep_rover.py` | separa e redimensiona o modelo 3D |

O que se mediu (22/dez/2026, 0,1 m/s, 8 e 16 sub-passos concordam):

| | Lua | Terra |
|---|---|---|
| maior rampa, chegando do plano a 0,2 m/s (`demo/ensaio_rampa.gd`) | 22° | 21° |
| maior rampa, largado parado em solo intacto (±1° pela célula) | 17° | 13° |
| patinação a 10° | 41 % | 29 % |
| afundamento parado | 6–7 mm | 20–23 mm |

O limite depende de como se chega: largado parado, o rover fica preso no próprio
buraco e atola antes. Por isso 17° não é "o máximo que ele sobe".

Degrau rígido na Lua, com quina viva (`--edge-radius=0`): sobe 5 cm e para em 6. Sem
a opção, o Jolt arredonda a aresta com até 50 mm e o mesmo rover sobe 8 cm. `rover_probe celula` compara o solo com a integral de
Bekker–Janosi sobre o arco: a carga bate em 0,5 % e a tração fica abaixo da conta
(5 a 23 % com patinação de 20 a 60 %), convergindo com célula menor.

Medidas com fonte: 26 kg (ISRO), 680 mm entre eixos e 750 mm de largura (Iyer et
al., *Current Science* 128, 2025), solo de projeto do LRV (Carrier, LPI). **Sem
fonte primária:** raio de 85 mm (RoverDevKit, que cita a ISRO), divisão da massa,
cursos e torque (OmniLRS), geometria da barra diferencial e atrito roda–rocha
(meus). Fora do modelo: garras, solo empurrado para os lados, afundar mais por
patinar e mudança das constantes do solo com a gravidade.
O Pragyan foi feito para 1 cm/s; a demo anda a 20 cm/s.

## Roda isolada e ensaios de dezembro

Em `gdjolt`, compile apenas os bancos contra a biblioteca estática **já existente**.
Use o `JOLT_ROOT` correspondente à biblioteca. Nesta cópia, a ABI aceita os
[cabeçalhos desta revisão](https://github.com/jrouwe/JoltPhysics/tree/a4b24c3fadd7eade0435f27e9d6a07564273eb5f)
em `build/abi/Jolt` (5.6.1), apesar do 5.6.0 do cache do CMake.
Caso falte a pasta ignorada, este trecho recupera só os cabeçalhos em `gdjolt`.

```bash
mkdir -p build/abi
curl --fail --location https://codeload.github.com/jrouwe/JoltPhysics/tar.gz/a4b24c3fadd7eade0435f27e9d6a07564273eb5f | tar -xz -C build/abi --strip-components=1 --wildcards '*/Jolt/*.h' '*/Jolt/*.inl'
```

Com os cabeçalhos e a biblioteca compatíveis, compile em sequência.

```bash
export JOLT_ROOT=build/abi
./tools/build_probe.sh wheel_probe && ./build/tools/wheel_probe --sanity
./tools/build_probe.sh rover_probe
```

Da **raiz do repositório**, refaça a tabela da roda com um comando.
A varredura roda os controles antes da matriz. Para comparar sem substituir
os CSV de referência, use outro destino, por exemplo `--out=gdjolt/build/repeticao`.

```bash
gdjolt/build/tools/wheel_probe --sweep --out=gdjolt/results/roda-degrau
```

`--trial --height=0.0085` roda uma altura em metros e `--bisect` procura uma
fronteira. Os dois aceitam `--shape=cilindro` ou `--shape=esfera`,
`--radius=0.085 --mu=1 --speed=0.05 --substeps=8 --vsteps=30 --psteps=6 --box=0`
e, só no cilindro, `--convex=0`. Estes valores são os padrões. Use `--out=DIR`
em diretório separado para gravar o detalhe. Sem ele, a saída vai ao terminal.
Os parâmetros `--slop` e `--tolerance` estão em metros, e `--epa` é o critério
relativo de parada do cálculo de profundidade. A referência usa 0,0001r,
0,00001r e 10⁻⁸, respectivamente. O motor aplica só torque. Nenhuma guia segura a roda contra a quina.
O [balanço de forças](results/roda-degrau/deducao.md) explica por que o limite aqui é diferente
do calculado em `degrau_quasiestatico.py` para o 4×4.

- Em `limites.csv`, L é a maior altura que subiu, U a falha vizinha. Os erros
  são 100(h/h* − 1) em cada ponta. Um campo vazio indica dado inaplicável ou
  busca suspensa, conforme `estado`. A caixa arredondada fica fora desse erro.
- `tentativas.csv` e `contatos.csv` não são versionados: a varredura acima os
  refaz, e o verificador precisa deles.
- Em `tentativas.csv`, `caso,id` identifica uma execução. Separe o movimento
  observado (`bruto`) da aceitação física (`valida,motivo`). Os sufixos
  `_r` indicam frações do raio. `contatos.csv` acrescenta o passo e registra os
  primeiros impulsos dos controles e das repetições na fronteira. A projeção
  usa a resultante no plano YZ e a normal orientada da caixa para a roda.
- Em `rampas.csv`, a chave é modo, gravidade, subpassos e grau. `rampa`
  inclina a gravidade e parte do repouso. `chegada` usa gravidade vertical e a
  pista Ramp. `entrada_m_s` é a velocidade longitudinal do centro em z = 1,5 m.
  `dz_a_m` e `dz_b_m` são os avanços nos dois últimos períodos de 5 s.
  `sem_tempo` indica que alguma traseira ainda estava na entrada da rampa.
- Em `solo.csv`, a chave é célula, afundamento e patinação. W é a carga,
  DP a tração líquida e T o torque. As diferenças são grade menos integral.

```bash
gdjolt/build/tools/rover_probe rampa --gravity=1.62 --speed=0.1 --substeps=8 --cell=0.01 --faixa=0,30,1 --csv
gdjolt/build/tools/rover_probe chegada --gravity=1.62 --speed=0.2 --substeps=8 --cell=0.01 --faixa=0,30,1 --csv
gdjolt/build/tools/rover_probe celula --cell=0.01 --csv
python3 gdjolt/tools/verificar_degrau.py
```

Repita as rampas com 16 subpassos e ambas as séries com gravidade 9,81.
Repita a célula com 0,005 m. A coluna `command` reproduz a linha a partir da raiz.
O verificador lê os cinco arquivos salvos. Veja o [registro da execução](results/roda-degrau/execucao.md).
