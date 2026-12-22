import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

/**
 * Doc técnica · Dinâmica multicorpo · Sessão de 15/dez/2026.
 * Décima entrada da frente: o carro com mola vestido com um modelo 3D de buggy
 * ("Buggy_2", Rzyas, CC-BY-4.0). Nota de escolha do modelo + medição no degrau
 * contra o carro-caixa.
 *
 * Fonte: gdjolt/src/car_rig.h (BuggyParams), gdjolt/tools/vehicle_probe.cpp
 * (--rig=buggy, --sweep, --friction), gdjolt/demo/buggy.tscn e
 * gdjolt/demo/verify_buggy.gd. Tabelas coladas da saída do banco, com 4 e 8
 * sub-passos; montagem revisada pelo revisor-fisico antes de medir.
 *
 * Renderiza sob `.dossie .tecnica .mcorpo`, sem CSS próprio.
 */

// Ids do YouTube (ordem conferida pelo título, via oEmbed).
const VIDEOS = {
  geral20: 'DnyAb5_VQ9Q',
  lateral30: 'YqZ-MB2eRaI',
};

/** Um vídeo do YouTube embutido, com a legenda e o link direto logo abaixo. */
function Video({id, title, children}) {
  if (!id) {
    return null;
  }
  return (
    <figure className="shot">
      <iframe
        src={`https://www.youtube-nocookie.com/embed/${id}`}
        title={title}
        loading="lazy"
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        allowFullScreen
      />
      <figcaption>
        {children}{' '}
        <a href={`https://youtu.be/${id}`} target="_blank" rel="noopener noreferrer">
          ↗ youtube
        </a>
      </figcaption>
    </figure>
  );
}

const MODELO_URL = 'https://sketchfab.com/3d-models/buggy-2-983dc960e4c34a2688456b3c31821cd9';

// Saída de `vehicle_probe --sweep --substeps=4` e `--substeps=8`, atrito 1.
// [degrau, carro s4, carro s8, buggy s4, buggy s8, geom. carro, geom. buggy]
// geom. = asin(h / entre-eixos), a inclinação de um chassi rígido apoiado nas
// duas rodas com uma em cima do degrau.
const INCL = [
  ['0,10', '2,95', '2,96', '4,08', '4,12', '2,05', '2,64'],
  ['0,20', '5,76', '5,80', '7,97', '8,01', '4,10', '5,28'],
  ['0,30', '8,14', '8,15', '11,35', '11,38', '6,15', '7,94'],
  ['0,40', '10,17', '10,15', '13,86', '13,81', '8,21', '10,61'],
  ['0,50', '12,23', '12,20', '16,44', '16,40', '10,29', '13,31'],
];

// `--sweep --friction=0.7`, 4 e 8 sub-passos (iguais nas duas colunas).
const ATRITO = [
  ['0,25', 'sobe', 'sobe'],
  ['0,30', 'sobe', 'sobe'],
  ['0,35', 'não', 'sobe'],
  ['0,40', 'não', 'não'],
];

// `vehicle_probe --testers --substeps=8` (o pulo só converge com 8), roda
// dianteira: [degrau, carro pen., carro pulo, buggy pen., buggy pulo].
const TESTERS = [
  ['0,10', '0,010', '1,05', '0,010', '0,73'],
  ['0,20', '0,016', '1,17', '0,014', '1,14'],
  ['0,30', '0,022', '1,05', '0,021', '0,99'],
  ['0,40', '0,022', '1,22', '0,022', '1,19'],
  ['0,50', '0,022', '1,33', '0,022', '1,26'],
];

// Degrau de 0,20 m, atrito 1: o carro-caixa trocando UMA coisa de cada vez
// pela do buggy. Caixa do colisor fixa em 4,0 × 1,8 m nas linhas de medida.
// `vehicle_probe --rig=carro --car-box=4.0,1.8 [--car-radius=0.347]
// [--car-axle=1.086] [--car-track=0.709] --quiet`, 4 e 8 sub-passos.
// [o que mudou, incl. s4, incl. s8]
const SEPARA = [
  ['nada (carro-caixa)', '5,76', '5,80'],
  ['só o raio (0,30 → 0,347 m)', '5,73', '5,76'],
  ['só a bitola (1,80 → 1,418 m)', '5,76', '5,80'],
  ['só o entre-eixos (2,80 → 2,172 m)', '8,15', '8,21'],
  ['as três medidas', '8,10', '8,15'],
  ['buggy de verdade (caixa 3,56 × 1,418 m)', '7,97', '8,01'],
];

// Mesmo degrau, só a caixa do colisor muda (--car-box=C,L), 4 / 8 sub-passos.
// [caixa, carro s4, carro s8, buggy s4, buggy s8]
const CAIXA = [
  ['a própria (carro 4,0 × 1,8 · buggy 3,56 × 1,418)', '5,76', '5,80', '7,97', '8,01'],
  ['do tamanho do modelo (3,38 × 1,38)', '5,60', '5,62', '7,90', '7,94'],
  ['a do carro-caixa (4,0 × 1,8)', '5,76', '5,80', '8,10', '8,15'],
  ['a do buggy (3,56 × 1,418)', '5,66', '5,68', '7,97', '8,01'],
];

function Sobe({v}) {
  return <td>{v === 'sobe' ? <b className="yes">sobe</b> : <b className="no">não</b>}</td>;
}

export default function DossieBuggy() {
  const molaHref = useBaseUrl('/docs/multicorpo/roda-com-mola');
  const roadmapHref = useBaseUrl('/docs/roadmaps/semana-2026-12-09');

  return (
    <div className="dossie tecnica mcorpo">
      {/* faixa de telemetria */}
      <div className="telemetry-strip">
        <span>
          <span className="dot" />
          sessão · 15 dez
        </span>
        <span>
          modo · <b>escolha + medição</b>
        </span>
        <span>
          modelo · <b>Buggy_2 · CC-BY-4.0</b>
        </span>
        <span>
          código · <b>BuggyParams · car_rig.h</b>
        </span>
        <span>
          estado · <b>buggy no Jolt, medido</b>
        </span>
      </div>

      {/* hero */}
      <header className="hero-block">
        <div className="eyebrow">Multicorpo de verdade · o veículo off-road</div>
        <h1>
          Um buggy <span className="accent">de verdade</span>.
        </h1>
        <p className="lede">
          O <a href={molaHref}>carro com mola</a> resolveu a colisão da roda. O
          item seguinte da lista do professor era trocar a caixa por um{' '}
          <b>veículo off-road de verdade</b>. Escolhi um modelo 3D de buggy com
          licença aberta, tirei dele as medidas da roda e do chassi e vesti a
          mesma montagem física. Massa, mola e motor continuam os mesmos, então
          o que muda entre os dois é só a geometria.
        </p>

        <div className="callout" style={{marginTop: 22}}>
          <b>O resultado em uma linha:</b> o buggy sobe tudo o que o carro-caixa
          sobe e, com μ = 0,7, sobe <b>0,35 m</b>, enquanto o carro-caixa para em
          0,30 m. É a roda maior (0,347 contra 0,30 m). Em troca, o chassi
          inclina mais: <b>7,97°</b> contra 5,76° no degrau de 0,20 m. O teste
          de controle mostrou que essa diferença vem toda do entre-eixos mais
          curto, e não da caixa do colisor (fim da seção 03).
        </div>

        <div className="hero-meta">
          <span>
            a entrada anterior · <a href={molaHref}>A roda de verdade, com mola</a>
          </span>
          <span>
            o plano · <a href={roadmapHref}>semana 9–15/dez</a>
          </span>
        </div>
      </header>

      {/* 01 · a escolha */}
      <section>
        <div className="sec-head">
          <span className="sec-num">01</span>
          <h2>A escolha do modelo</h2>
        </div>
        <p className="sec-intro">
          O modelo é só a casca visual. Quem simula continua sendo o{' '}
          <code>car_rig.h</code>. Exigi licença CC0 ou CC-BY, rodas separáveis
          do chassi, escala de veículo real e glTF. Levantei sete buggies CC-BY
          no Sketchfab e conferi licença, faces e download pela API pública
          deles. Descartei os pagos do CGTrader (royalty-free, não CC) e um
          CC-BY-NC.
        </p>

        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>Modelo</th>
                <th>Autor</th>
                <th>Faces</th>
                <th>Por que sim ou não</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>
                  <b>Buggy_2</b>
                </td>
                <td>Rzyas</td>
                <td className="mono">36 k</td>
                <td>
                  <b className="yes">escolhido</b>: o mais leve, chassi e rodas em
                  peças diferentes
                </td>
              </tr>
              <tr>
                <td>Buggy-Vehicle Model</td>
                <td>Polygonyes</td>
                <td className="mono">115 k</td>
                <td>estilizado, proporção de brinquedo</td>
              </tr>
              <tr>
                <td>Sci-Fi Buggy</td>
                <td>tiyamakes</td>
                <td className="mono">162 k</td>
                <td>visual de ficção científica</td>
              </tr>
              <tr>
                <td>Low Poly Buggy</td>
                <td>ivan884000</td>
                <td className="mono">196 k</td>
                <td>pesado para dois veículos lado a lado na cena</td>
              </tr>
              <tr>
                <td>Dune Buggy</td>
                <td>yellingorange</td>
                <td className="mono">208 k</td>
                <td>o mais "buggy de areia", mas pesado</td>
              </tr>
              <tr>
                <td>Buggy car · car buggy</td>
                <td>Trimatric · shahabahmed</td>
                <td className="mono">245–285 k</td>
                <td>pesados</td>
              </tr>
            </tbody>
          </table>
        </div>

        <p style={{marginTop: 22}}>
          O Buggy_2 veio com duas surpresas. As <b>quatro rodas são uma malha só</b>,
          separada do chassi. Separei por peças soltas no Blender, por script
          (<code>gdjolt/tools/prep_buggy.py</code>), e agrupei por quadrante. E a <b>escala veio ~2× maior</b> que um buggy
          real: 6,8 m de comprimento e roda de 1,39 m de diâmetro. A proporção
          parece a de um buggy de areia, então reduzi tudo por <b>0,5</b> (entre-eixos de
          2,17 m e roda de 0,69 m). O tamanho de referência é estimativa minha,
          sem fonte, e fica para confirmar.
        </p>
      </section>

      {/* 02 · as medidas */}
      <section>
        <div className="sec-head">
          <span className="sec-num">02</span>
          <h2>As medidas que vão para a física</h2>
        </div>
        <p className="sec-intro">
          Medi nas malhas separadas, já em escala. As quatro rodas saem
          idênticas e simétricas. Viraram o <code>BuggyParams()</code> do{' '}
          <code>car_rig.h</code>. O resto do <code>CarParams</code> fica igual ao
          do carro-caixa.
        </p>

        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>Item</th>
                <th>carro-caixa</th>
                <th>buggy (Buggy_2 × 0,5)</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Raio · largura da roda</td>
                <td className="mono">0,30 · 0,20 m</td>
                <td className="mono">0,347 · 0,224 m</td>
              </tr>
              <tr>
                <td>Bitola</td>
                <td className="mono">1,80 m</td>
                <td className="mono">1,418 m</td>
              </tr>
              <tr>
                <td>Entre-eixos</td>
                <td className="mono">2,80 m</td>
                <td className="mono">2,172 m</td>
              </tr>
              <tr>
                <td>Carroceria</td>
                <td className="mono">caixa 4,0 × 1,8 m</td>
                <td className="mono">
                  modelo 3,38 × 1,38 m · colisor ainda caixa 3,56 × 1,42 m
                </td>
              </tr>
              <tr>
                <td>Massa · mola · motor</td>
                <td colSpan={2} className="mono">
                  iguais: 1500 kg (4 × 50 de roda) · 1,5 Hz, ζ 0,5, k = 28 869
                  N/m · 1,5 m/s
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="callout" style={{marginTop: 22}}>
          <b>Massa sem fonte.</b> Não achei massa de buggy com fonte, então
          mantive os 1500 kg do carro-caixa. Um buggy real anda na faixa de
          centenas de quilos, e um Baja SAE fica perto de 300 kg com piloto.
          Isso fica como pergunta para o professor.
        </div>

        <p style={{marginTop: 22}}>
          No Godot, a cena <code>demo/buggy.tscn</code> põe o carro-caixa e o
          buggy lado a lado. Cada peça do modelo é um <code>.glb</code> pendurado
          no nó que o <code>JoltCar</code> move (propriedade{' '}
          <code>preset = Buggy</code>). A verificação headless{' '}
          <code>verify_buggy.gd</code> confere que as malhas carregam, que a
          roda dianteira cai na posição da física (erro abaixo de 0,01 mm; o script tolera 20 mm) e que o buggy sobe o
          degrau. Ela também imprime a inclinação máxima: na cena sai{' '}
          <b>7,96°</b>, contra 7,97° no banco.
        </p>
      </section>

      {/* 03 · a medição */}
      <section>
        <div className="sec-head">
          <span className="sec-num">03</span>
          <h2>A medição no degrau</h2>
        </div>
        <p className="sec-intro">
          A varredura de sempre: degrau de 0,10 a 0,50 m, 1,5 m/s e 12 s de
          manobra. "Sobe" quer dizer que a roda traseira passou da face. Rodei
          com 4 e 8 sub-passos e as duas rodadas concordam em tudo.
        </p>

        <h3>Inclinação máxima do chassi, atrito 1 (graus, 4 / 8 sub-passos)</h3>
        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>Degrau</th>
                <th>carro-caixa</th>
                <th>buggy</th>
                <th>geometria carro · buggy</th>
              </tr>
            </thead>
            <tbody>
              {INCL.map(([h, c4, c8, b4, b8, gc, gb]) => (
                <tr key={h}>
                  <td className="mono">{h} m</td>
                  <td className="mono">
                    {c4} / {c8}
                  </td>
                  <td className="mono">
                    {b4} / {b8}
                  </td>
                  <td className="mono">
                    {gc} · {gb}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Com atrito 1, os dois sobem todos os degraus até 0,50 m. A coluna
          "geometria" é asin(h / entre-eixos), o quanto um chassi rígido inclina
          com uma roda em cima do degrau. O buggy tem entre-eixos menor, então
          inclina mais mesmo sem dinâmica nenhuma.
        </p>

        <Video id={VIDEOS.geral20} title="Buggy no Jolt: degrau de 0,20 m">
          Degrau de 0,20 m, vista geral: o carro-caixa e o buggy lado a lado. O
          placar fecha em 5,76° e 7,96°. O "passou em" não compara os dois
          direto (seção 04).
        </Video>
        <Video id={VIDEOS.lateral30} title="Buggy no Jolt: degrau de 0,30 m, de perfil">
          Degrau de 0,30 m, a câmera seguindo o buggy de lado. Inclinação
          máxima de 11,33° (no banco, 11,35°).
        </Video>

        <h3>Até onde sobe com μ = 0,7 (4 e 8 sub-passos iguais)</h3>
        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>Degrau</th>
                <th>carro-caixa · r 0,30</th>
                <th>buggy · r 0,347</th>
              </tr>
            </thead>
            <tbody>
              {ATRITO.map(([h, c, b]) => (
                <tr key={h}>
                  <td className="mono">{h} m</td>
                  <Sobe v={c} />
                  <Sobe v={b} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          É o mesmo padrão da <a href={molaHref}>entrada anterior</a>: com atrito
          baixo, o limite fica perto do raio da roda. A roda do buggy é 4,7 cm
          maior e ele leva mais um degrau.
        </p>

        <h3>A roda continua colidindo como roda (atrito 1, 8 sub-passos)</h3>
        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>Degrau</th>
                <th>carro-caixa · penetração · pulo</th>
                <th>buggy · penetração · pulo</th>
              </tr>
            </thead>
            <tbody>
              {TESTERS.map(([h, cp, cv, bp, bv]) => (
                <tr key={h}>
                  <td className="mono">{h} m</td>
                  <td className="mono">
                    {cp} m · {cv} m/s
                  </td>
                  <td className="mono">
                    {bp} m · {bv} m/s
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          As medidas da <a href={molaHref}>entrada anterior</a>, na roda
          dianteira: quanto ela invade o degrau, de perfil, e a maior
          velocidade vertical dela. A roda maior não muda a colisão: a
          penetração fica entre 1 e 2 cm nos dois, e o pulo do buggy é igual ou
          um pouco menor. Para comparar, o raio do lumped deixa a roda entrar
          20 cm e pular a 12 m/s no degrau de 0,20 m.
        </p>

        <h3>De onde vem a inclinação extra (teste de controle, 15/dez)</h3>
        <p>
          Na primeira versão desta entrada, a minha hipótese era que metade da
          inclinação extra vinha da caixa do colisor. Para testar, troquei só a
          caixa, com as rodas no lugar, no degrau de 0,20 m (graus, 4 / 8
          sub-passos):
        </p>
        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>Caixa do colisor</th>
                <th>carro-caixa</th>
                <th>buggy</th>
              </tr>
            </thead>
            <tbody>
              {CAIXA.map(([c, c4, c8, b4, b8]) => (
                <tr key={c}>
                  <td>{c}</td>
                  <td className="mono">
                    {c4} / {c8}
                  </td>
                  <td className="mono">
                    {b4} / {b8}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          <b>A hipótese caiu.</b> Trocar a caixa muda a inclinação em menos de
          0,2°, e a diferença entre os dois carros é de 2,2°. Então troquei
          as medidas das rodas do carro-caixa pelas do buggy, uma por vez, com a
          caixa fixa em 4,0 × 1,8 m:
        </p>
        <div className="tbl-wrap">
          <table className="ctab">
            <thead>
              <tr>
                <th>O que mudou no carro-caixa</th>
                <th>incl. máx (4 / 8 sub-passos)</th>
              </tr>
            </thead>
            <tbody>
              {SEPARA.map(([o, s4, s8]) => (
                <tr key={o}>
                  <td>{o}</td>
                  <td className="mono">
                    {s4} / {s8}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          <b>Toda a inclinação extra vem do entre-eixos.</b> Só com o
          entre-eixos do buggy, o carro-caixa já inclina 8,15°, um pouco mais
          que o próprio buggy. O raio e a bitola mudam no máximo 0,04°. A sobra
          acima da coluna "geometria" também cresce com o entre-eixos mais
          curto, então ela é dinâmica (o chassi balançando na mola), não um
          efeito da caixa. <b>Hipótese, não testada:</b> com a mesma mola, o
          entre-eixos menor deixa a arfagem mais mole, e o chassi gira mais
          antes de a mola segurar.
        </p>
      </section>

      {/* 04 · ressalvas */}
      <section>
        <div className="sec-head">
          <span className="sec-num">04</span>
          <h2>O que estes números não dizem</h2>
        </div>
        <p className="sec-intro">
          Pontos que o <code>revisor-fisico</code> levantou antes de eu
          publicar:
        </p>
        <ul>
          <li>
            <b>A inclinação extra não é toda do modelo.</b> Acima da geometria,
            o carro-caixa passa ~40% (5,76° contra 4,10°) e o buggy ~51% (7,97°
            contra 5,28°). A geometria explica só cerca de metade da diferença
            entre os dois. <b>Hipótese, ainda não medida:</b> o resto vem da
            inércia de arfagem, que sai da caixa do colisor. Essa caixa herdou
            a folga e a altura do carro-caixa e não vem do modelo. A mesma mola
            em Hz isola o movimento vertical (mesmo afundamento de 11,0 cm),
            mas não garante a mesma arfagem. O teste de controle é rodar com
            outra caixa. <b>Atualização · 15/dez:</b> testei e a hipótese
            caiu. A caixa muda menos de 0,2°, e toda a diferença vem do
            entre-eixos (fim da seção 03).
          </li>
          <li>
            <b>Tempo de travessia: não compare direto.</b> O "passou" usa
            entre-eixos e raio de cada montagem, então o buggy tem menos chão
            para andar. O andar livre é 5,13 s no carro e 4,96 s no buggy.
            Descontado isso, o buggy passa um pouco mais rápido pela face nos
            degraus do meio, até 0,2 s (0,35 m: 0,44 contra 0,67 s), e fica
            igual a 0,50 m. A resolução da tabela é de 0,1 s.
          </li>
          <li>
            <b>A altura do chassi é geometria.</b> Parado em chão plano, o buggy
            fica 4,7 cm mais alto (0,917 contra 0,870 m) porque a roda é 4,7 cm
            maior. Não é desempenho.
          </li>
        </ul>
      </section>

      {/* fontes */}
      <section className="refs">
        <div className="sec-head">
          <span className="sec-num">↗</span>
          <h2>Fontes e créditos</h2>
        </div>

        <div className="rgrp">
          <h4>O modelo</h4>
          <a href={MODELO_URL} target="_blank" rel="noopener noreferrer">
            <span className="rd">
              This work is based on "Buggy_2" by Rzyas, licensed under CC-BY-4.0
            </span>
            <span className="rk">↗ sketchfab</span>
          </a>
          <a href="http://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">
            <span className="rd">Creative Commons Attribution 4.0</span>
            <span className="rk">↗ licença</span>
          </a>
        </div>
      </section>
    </div>
  );
}
