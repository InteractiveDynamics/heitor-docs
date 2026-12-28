# Quanto o outro eixo empurra a roda no degrau

**Resposta:** o empurrão é grande, mas não explica o excesso, porque a conta já o inclui: medido e previsto diferem no máximo 1,1% na referência. Cerca de três quartos do excesso vêm da quina do degrau, que o Jolt arredonda com raio de 50 mm e a conta supõe viva. O resto, de 6 a 14 mm, está só em parte explicado.

## Para falar na reunião

> O carro simulado subia degraus uns 20% mais altos do que a minha conta previa. Eu desconfiava do empurrão do outro eixo e medi as forças dentro da simulação. O empurrão existe e é enorme: sem ele, a roda subiria só 10 cm, em vez de 32. Mas a minha conta já contava com ele, e o valor medido bate com o previsto dentro de 1%. A diferença principal era outra: na simulação, a quina do degrau é arredondada, com 5 cm de raio, e na conta ela é viva. Quando deixei a quina viva também na simulação, o carro passou de 32 para 27 cm, e a conta dá 26. Sobra pouco mais de 1 cm. Parte disso vem de como o programa trata o contato, e parte eu ainda não sei explicar.

## O que foi medido

Referência: 0,1 m/s, 4 subpassos, 10/2 iterações, mola de 1,5 Hz. "Banco" é a maior altura que subiu em 98 s, com resolução de 1 mm. Quem limita é sempre o eixo traseiro.

| | atrito | conta publicada | conta com quina de 50 mm | banco, quina de 50 mm | banco, quina viva |
|---|---:|---:|---:|---:|---:|
| carro | 1,0 | 258 | 304 | **318** | **272** |
| carro | 0,8 | 199 | 234 | 245 | 213 |
| carro | 0,6 | 135 | 158 | 166 | 150 |
| buggy | 1,0 | 269 | 311 | **322** | **280** |
| buggy | 0,8 | 208 | 240 | 252 | 220 |
| buggy | 0,6 | 143 | 164 | 170 | 157 |

Alturas em mm. Fontes: `limites.csv` (`empurrao_eixos.py limites`) e `termos.csv` (`empurrao_eixos.py comparar`).

### Forças com a roda traseira travada na quina

Atrito 1, 1 mm acima do limite, média do último segundo. Forças em N, somadas nas duas rodas do eixo. O carro pesa 14.715 N.

| | carro (319 mm) | buggy (323 mm) |
|---|---:|---:|
| normal na quina | 7.518 | 7.619 |
| tangencial na quina, para cima | 7.536 | 7.632 |
| apoio que resta no piso | 70 | 71 |
| horizontal do chassi na roda traseira (o empurrão que chega) | 6.562 | 5.810 |
| vertical do chassi na roda traseira, para baixo | 7.389 | 8.117 |
| mola traseira | 8.219 | 9.084 |
| carga no eixo dianteiro, já em cima | 6.458 | 5.718 |
| tração do eixo dianteiro | 6.457 | 5.717 |
| mola dianteira | 4.412 | 3.428 |
| aceleração do centro de massa (m/s²) | 0,004 | 0,004 |

Fonte: `medidas.csv` (`empurrao_eixos.py medir`), linhas `travado`. A tangencial passa 0,2% da normal: o Jolt limita o atrito com a normal da iteração anterior.

### Forças quando a roda dianteira bate na quina

Média dos primeiros 0,1 s sem apoio no piso, no limite (carro 318 mm, buggy 322 mm), atrito 1.

| | carro | buggy |
|---|---:|---:|
| normal / tangencial na quina | 10.537 / 6.216 | 11.113 / 5.027 |
| horizontal do chassi na roda dianteira | 9.885 | 9.901 |
| vertical do chassi na roda dianteira, para baixo | 6.058 | 5.955 |
| mola dianteira | 6.080 | 5.983 |
| carga / tração do eixo traseiro | 8.182 / 7.998 | 8.148 / 7.758 |
| aceleração horizontal do centro de massa (m/s²) | −1,24 | −1,46 |

Aqui há um freio: o carro ainda perde velocidade ao bater. Com janelas de 0,05 e 0,2 s, a horizontal no carro vai de 10.558 a 9.536 N. **Use como ordem de grandeza.** O eixo dianteiro sobe logo e nunca trava; por isso não há medida parada dele. A conta com a quina de 50 mm também diz que ele não limita. As janelas `subindo` da traseira têm o mesmo problema.

### O balanço fecha

Contato, junta e movimento vêm de fontes independentes do Jolt. Nas 322 janelas usadas, a soma das forças menos massa × aceleração não passa de **0,022 N** em cada roda, no chassi e no carro (colunas `res_*` de `medidas.csv`; o aceito era 147 N). O maior resíduo fora das janelas foi 0,10 N, na queda inicial. O momento em torno do centro de massa fecha em até 17 N·m nos seis casos de referência, contra um peso × meio entre-eixos de cerca de 20.000 N·m.

## Comparação com a conta

### O empurrão

| | atrito | medido (N) | a conta já supõe (N) | diferença | vale em altura |
|---|---:|---:|---:|---:|---:|
| carro | 1,0 | 6.457 | 6.384 | +1,1% | 1,9 mm |
| carro | 0,8 | 5.198 | 5.143 | +1,1% | 1,6 mm |
| carro | 0,6 | 3.955 | 3.928 | +0,7% | 0,8 mm |
| buggy | 1,0 | 5.717 | 5.720 | 0,0% | −0,1 mm |
| buggy | 0,8 | 4.689 | 4.680 | +0,2% | 0,3 mm |
| buggy | 0,6 | 3.657 | 3.653 | +0,1% | 0,1 mm |

A conta aqui usa a quina de 50 mm, na altura em que o banco travou. Nos 46 casos rodados, a diferença fica entre −2,0% e +2,0%. Sem empurrão nenhum, a roda do carro com atrito 1 subiria 103 mm.

### Cada termo, em mm

Troca-se uma suposição da conta pelo valor medido, acumulando da esquerda para a direita. Quina de 50 mm.

| | atrito | excesso | quina | afundamento | inclinação e CM | normal do Jolt | atrito real | movimento | resto no piso | **sem explicação** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carro | 1,0 | 60 | +46,5 | +0,6 | −2,0 | +5,9 | +0,4 | −0,2 | +3,7 | **5,5** |
| carro | 0,8 | 46 | +34,8 | +0,0 | −1,4 | +5,3 | −0,2 | +0,2 | +2,6 | **4,8** |
| carro | 0,6 | 31 | +23,1 | −4,1 | −0,8 | +4,8 | −0,2 | −0,7 | +5,2 | **3,7** |
| buggy | 1,0 | 53 | +42,1 | +0,3 | −5,4 | +6,2 | +0,3 | −0,2 | +3,7 | **5,8** |
| buggy | 0,8 | 44 | +31,5 | −1,2 | −3,6 | +5,8 | +0,0 | +0,1 | +6,1 | **4,9** |
| buggy | 0,6 | 27 | +21,0 | −5,7 | −2,0 | +5,0 | −0,1 | +0,0 | +4,9 | **4,0** |

A quina responde por 72 a 80% do excesso, os outros termos por 8 a 17%, e 9 a 15% ficam sem explicação. As colunas `sozinho_*` de `termos.csv` trazem cada termo aplicado sozinho depois da quina; a ordem quase não muda as parcelas.

"Atrito real", "movimento" e "resto no piso" descrevem o estado medido. Com todos os termos medidos, a conta quase tem de devolver a altura medida: isso confere a medida, mas não prova causa. Prova de causa só há para a quina, porque ela foi mudada no banco.

**Normal do Jolt.** O programa reaproveita o contato até a roda girar 2°, e a direção guardada gira junto com a roda. Em média, a quina parece 1,0° mais deitada do que é.

## Mudando uma coisa por vez

Atrito 1, limite em mm:

| mudança | carro, 50 mm | carro, viva | buggy, 50 mm | buggy, viva |
|---|---:|---:|---:|---:|
| referência | 318 | 272 | 322 | 280 |
| quina de 25 mm | 294 | | 301 | |
| velocidade 0,05 m/s | 315 * | 272 | 321 | 293 * |
| mola 3 Hz | 318 | 273 | 325 | 284 |
| mola 15 Hz (quase travada) | 319 | 270 | 328 | 286 |
| folga de penetração 1 mm | 316 | 273 | 321 | 281 |
| contato refeito em todo subpasso | 305 | 295 * | 308 | 310 * |

- **Só a quina move o limite de forma grande e prevista.**
- **Velocidade, folga e mola** mudam pouco. A 15 Hz, o curso varia menos de 0,5 mm em relação ao carro parado: vale como travada. No buggy, a mola dura soma 6 mm: sem afundar a traseira, some a perda de 5 mm da coluna "inclinação e CM".
- **Atrito:** o excesso cai junto com ele, mas a quina cai na mesma proporção. O empurrão medido segue igual ao previsto nos três atritos.
- **Refazer o contato** faz a normal bater com a geometria. Mesmo assim o teste é **inconclusivo**: com quina viva o contato trepida e a roda sobe mais, não menos; com atrito 0,8 e 0,6 o limite do carro não cai.

\* Fronteira irregular: alguma altura vizinha deu o resultado oposto (coluna `vizinhos_fora_de_ordem` de `limites.csv`; no carro com 295 mm o contato trepida).

## Limites do método

- **O limite depende do tempo.** Perto dele a roda não para: rasteja e às vezes escapa. Com o dobro da duração, o carro (atrito 1) sobe até 2 mm a mais e o buggy, nada. Com atrito 0,8, os dois ainda sobem a 8 mm acima, a maior altura testada (`duracao.csv`, `empurrao_eixos.py duracao`). Leia os limites com folga de quase 1 cm. O efeito da quina, de 42 a 46 mm com atrito 1, está bem acima disso; a sobra de 4 a 6 mm, não.
- Com atrito 0,6, a quina viva baixa o limite só 13 a 16 mm, contra 21 a 23 previstos. Ali a conclusão sobre a quina é mais fraca.
- Em 9 dos 46 casos, a roda escapou antes do fim. A janela usada termina 0,2 s antes disso (coluna `escapou_no_fim`).
- Só `carro` e `buggy`, na Terra, em 98 s (196 s a 0,05 m/s).

## Texto sugerido para a página do degrau

> A conta quasi-estática supõe quina viva; no banco, a aresta do degrau tem raio de 50 mm, o padrão do Jolt. Com atrito 1 e a 0,1 m/s, o carro sobe 318 mm com essa quina e 272 mm com a quina viva, contra 258 mm da conta. Medido na junta e no contato, o empurrão do outro eixo difere da conta em cerca de 1%: ele não explica o excesso.

## Como refazer

Em `gdjolt/`:

```bash
JOLT_ROOT=build/abi ./tools/build_probe.sh vehicle_probe
python3 tools/test_empurrao_eixos.py
python3 tools/empurrao_eixos.py comparar     # lê medidas.csv; segundos
```

Para medir de novo, apague os CSV desta pasta e rode `limites`, `duracao` e `medir`, nessa ordem. Leva uns 15 minutos, e os três retomam de onde pararam. Um ensaio só:

```bash
build/tools/vehicle_probe --rig=carro --speed=0.1 --substeps=4 --steps=5880 --quiet \
    --step-height=0.319 --forces=build/forcas.csv     # some --edge-radius=0 para a quina viva
```
