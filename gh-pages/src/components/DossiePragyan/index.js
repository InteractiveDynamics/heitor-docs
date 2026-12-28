import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

import videoRelevo from './video/relevo.mp4';
import videoPedras from './video/pedras.mp4';
import videoRampa15 from './video/rampa15.mp4';
import videoRampa20 from './video/rampa20.mp4';
import posterRelevo from './video/relevo.jpg';
import posterPedras from './video/pedras.jpg';
import posterRampa15 from './video/rampa15.jpg';
import posterRampa20 from './video/rampa20.jpg';

/**
 * Doc técnica · Dinâmica multicorpo · Sessão de 22/dez/2026.
 * Décima terceira entrada: o rover lunar (Pragyan) com barra diferencial, sobre
 * solo deformável próprio (Bekker + Janosi-Hanamoto em células de 1 cm).
 *
 * Fonte: gdjolt/src/rover_rig.h, lunar_soil.h, lunar_terrain.h e jolt_rover.*;
 * tabelas da saída de tools/rover_probe.cpp e demo/ensaio_rampa.gd, 8 e 16
 * sub-passos. Comandos em gh-pages/sources/README.md.
 */

const OMNILRS_URL = 'https://github.com/OmniLRS/OmniLRS';

const MEDIDAS = [
  ['Massa total', '26 kg', 'ISRO'],
  ['Entre-eixos (frente a trás)', '680 mm', 'Iyer et al., Current Science 128, 2025'],
  ['Largura por fora das rodas', '750 mm', 'Iyer et al., Current Science 128, 2025'],
  ['Raio da roda', '85 mm', 'RoverDevKit, que cita a ISRO'],
  ['Divisão da massa e cursos', '±25° rocker, ±35° bogie', 'estimativa do OmniLRS'],
  ['Torque por roda', '10 N·m', 'estimativa do OmniLRS'],
  ['Barra diferencial', 'alavanca 7 cm, haste 10 cm', 'minha, sem fonte'],
  ['Atrito roda–rocha', '0,6', 'meu, sem fonte'],
];

const SOLO = [
  ['n', '1', 'expoente do afundamento'],
  ['k_c', '1,4 kN/m²', 'coesão, na pressão'],
  ['k_φ', '820 kN/m³', 'atrito, na pressão'],
  ['c', '170 Pa', 'coesão, no cisalhamento'],
  ['φ', '35°', 'ângulo de atrito interno'],
  ['K', '1,78 cm', 'quanto escorregar até a tração encher'],
];

// `rover_probe celula` (10 mm) e `--cell=0.005`.
// [afundamento mm, patinação, tração conta, grade 10 mm, grade 5 mm]
const CELULA = [
  ['4 mm', '20 %', '0,388', '0,298 (−23 %)', '0,351 (−10 %)'],
  ['4 mm', '60 %', '1,414', '1,278 (−10 %)', '1,354 (−4 %)'],
  ['8 mm', '20 %', '1,435', '1,179 (−18 %)', '1,324 (−8 %)'],
  ['8 mm', '60 %', '4,539', '4,230 (−7 %)', '4,398 (−3 %)'],
  ['16 mm', '20 %', '5,731', '4,989 (−13 %)', '5,376 (−6 %)'],
  ['16 mm', '60 %', '14,026', '13,324 (−5 %)', '13,703 (−2 %)'],
];

// `rover_probe rampa`, patinação média, 8 / 16 sub-passos.
const RAMPA = [
  ['0°', '7,9 / 8,5 %', '4,8 / 4,8 %'],
  ['5°', '23,0 / 23,6 %', '15,5 / 15,6 %'],
  ['10°', '40,4 / 41,9 %', '28,6 / 29,5 %'],
  ['13°', 'sobe', '38,1 / 38,4 %'],
  ['14°', 'sobe', 'atola'],
  ['15°', '59,8 / 60,3 %', 'atola'],
  ['17°', '68,4 / 69,0 %', 'atola'],
  ['18°', 'atola', 'atola'],
];

// `ensaio_rampa.gd`, a 0,2 m/s, 8 e 16 sub-passos concordam no limite.
const LIMITES = [
  ['chegando do plano, a 0,2 m/s', '22°', '21°'],
  ['largado parado em solo intacto, a 0,1 m/s', '17°', '13°'],
];

// `rover_probe degrau --json --altura=H --edge-radius=0`, 8 / 16 sub-passos.
const DEGRAU = [
  ['3 cm', 'sobe', 'sobe'],
  ['4 cm', 'sobe', 'sobe'],
  ['5 cm', 'sobe', 'sobe / não sobe'],
  ['6 cm', 'não sobe', 'não sobe'],
  ['8 cm', 'não sobe', 'não sobe'],
];

function Tabela({cab, linhas}) {
  return (
    <div className="tbl-wrap">
      <table className="ctab">
        <thead>
          <tr>
            {cab.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={l.join()}>
              {l.map((v, i) => (
                <td key={i} className={i === 0 ? undefined : cab[i] === 'De onde vem' || cab[i] === 'O que é' ? 'fonte' : 'mono'}>
                  {v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Video({src, poster, titulo, children}) {
  return (
    <figure className="shot">
      <video src={src} poster={poster} aria-label={titulo} controls muted loop playsInline preload="none" width="1280" height="720" style={{height: 'auto'}} />
      <figcaption>{children}</figcaption>
    </figure>
  );
}

export default function DossiePragyan() {
  const luaHref = useBaseUrl('/docs/multicorpo/lua');
  const bogieHref = useBaseUrl('/docs/multicorpo/rocker-bogie');
  const chronoHref = useBaseUrl('/docs/multicorpo/gdchrono-comparado');
  const licencaHref = useBaseUrl('/rover/LICENCA.txt');

  return (
    <div className="dossie tecnica mcorpo">
      <header className="hero-block">
        <div className="eyebrow">Multicorpo de verdade · o rover lunar</div>
        <h1>Um rover num chão que afunda.</h1>
        <p className="lede">
          Até aqui o chão era concreto e o veículo era um carro. Agora o veículo
          é o <b>Pragyan</b>, o rover da Chandrayaan-3, com seis rodas e a barra
          diferencial que faltava, e o chão é um <b>solo que afunda</b>, guarda
          o sulco e só dá tração se a roda patinar.
        </p>
        <div className="telemetry-strip">
          <span>sessão · 22 dez</span>
          <span>
            montagem · <b>12 corpos, 13 juntas</b>
          </span>
          <span>
            solo · <b>células de 1 cm</b>
          </span>
          <span>
            código · <b>JoltRover · rover_probe</b>
          </span>
        </div>
      </header>

      <div className="callout">
        <b>O resultado em uma linha:</b> na Lua o rover sobe uma rampa de 22°
        quando chega embalado e só 17° quando arranca parado. Na Terra são 21° e
        13°. A diferença é o buraco: parado, ele cava embaixo de si mesmo e
        atola antes.
      </div>
      <div className="hero-meta">
        <span>
          a entrada anterior · <a href={luaHref}>O carro na Lua</a>
        </span>
      </div>

      <section>
        <Video src={videoRelevo} poster={posterRelevo} titulo="O rover dirigido no relevo lunar">
          O rover dirigido no relevo. O terreno é sintético: crateras sorteadas,
          não um lugar real da Lua. No canto, a patinação e o afundamento de
          cada roda.
        </Video>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">01</span>
          <h2>Por que o Pragyan</h2>
        </div>
        <p className="sec-intro">
          Eu precisava de um rover lunar real, com rocker-bogie e com medidas
          publicadas. O Pragyan tem as três coisas.
        </p>
        <p>
          O modelo 3D veio do <a href={OMNILRS_URL} target="_blank" rel="noopener noreferrer">OmniLRS</a>{' '}
          (BSD 3-Clause, <a href={licencaHref}>licença aqui</a>). Ele tinha
          718 mm entre os eixos e 943 mm de largura, e o publicado é 680 e
          750 mm. Então separei o modelo em peças no Blender e levei tudo às
          medidas publicadas. O OmniLRS não diz quem fez a malha original.
        </p>
        <p>
          Nem todo número tem fonte boa. Prefiro deixar isso na mesma tabela:
        </p>
        <Tabela cab={['Grandeza', 'Valor', 'De onde vem']} linhas={MEDIDAS} />
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">02</span>
          <h2>A montagem e a barra diferencial</h2>
        </div>
        <p className="sec-intro">
          São 12 corpos: chassi com o painel, dois rockers, dois bogies, seis
          rodas e a barra. As 13 juntas são 11 dobradiças e 2 hastes.
        </p>
        <p>
          A conta de graus de liberdade fecha: 12 corpos dão 72. As 11
          dobradiças tiram 55 e as hastes tiram 2. Sobram 15: 6 do rover solto,
          6 das rodas, 2 dos bogies e 1 dos rockers. O bogie fica{' '}
          <b>atrás</b>, ao contrário da{' '}
          <a href={bogieHref}>montagem anterior</a>, porque é assim no Pragyan.
        </p>
        <p>
          <b>A barra diferencial</b> era a pendência da entrada do bogie. Ela
          obriga os dois rockers a girar em sentidos opostos em relação ao
          corpo, e com isso o corpo fica com a média dos dois. Rodei com e sem
          ela, parado no plano:
        </p>
        <Tabela
          cab={['Montagem', 'Inclinação parado', 'Depois de andar 10 s']}
          linhas={[
            ['com a barra', '0,04°', '0,19°'],
            ['sem a barra', '13,9°', '20,6°'],
          ]}
        />
        <p>
          Sem ela o corpo tomba, porque o centro de massa fica acima dos
          pivôs. Antes eu tinha contornado isso pondo o pivô na altura do centro
          de massa. Agora não precisa mais.
        </p>
        <Video src={videoPedras} poster={posterPedras} titulo="O rover passando por um campo de pedras">
          Campo de pedras alternadas entre os lados. Os rockers giram em
          sentidos opostos e o corpo quase não inclina: no teste automático, no
          máximo 4,3° em todo o percurso.
        </Video>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">03</span>
          <h2>Um solo com memória</h2>
        </div>
        <p className="sec-intro">
          O chão é uma grade de células de 1 cm. A roda não colide com ele como
          corpo rígido: quem segura a roda é a soma das forças das células que
          ela toca. É a mesma ideia do SCM do Chrono, que o{' '}
          <a href={chronoHref}>GDChrono do professor</a> já usa.
        </p>
        <p>
          Cada célula responde com duas contas clássicas. A de <b>Bekker</b> dá
          a pressão a partir do afundamento <code>s</code>. A de{' '}
          <b>Janosi–Hanamoto</b> dá o cisalhamento a partir do quanto a borda da
          roda já escorregou, <code>j</code>:
        </p>
        <div className="formula">
          σ = (k_c / b + k_φ) · sⁿ
          <small>pressão: quanto o solo segura</small>
        </div>
        <div className="formula">
          τ = (c + σ · tan φ) · (1 − e^(−j / K))
          <small>cisalhamento: quanto o solo empurra</small>
        </div>
        <p>
          A segunda conta explica por que rover patina: sem escorregar, j é zero
          e não há tração nenhuma. Os parâmetros são os do projeto do LRV, o
          carro da Apollo (Carrier, LPI):
        </p>
        <Tabela cab={['Parâmetro', 'Valor', 'O que é']} linhas={SOLO} />
        <p>Duas decisões fizeram diferença:</p>
        <ul>
          <li>
            <b>O afundamento fica guardado no chão.</b> A célula lembra a parte
            que não volta. Isso deixa o sulco, e faz a roda de trás andar em
            solo já compactado.
          </li>
          <li>
            <b>O escorregamento fica guardado na roda, não no chão.</b> Na
            primeira versão ele morava na célula, e uma roda patinando no lugar
            acumulava sem fim: a tração saía até 80 % acima da conta. Cada ponto
            da borda agora conta o seu desde que tocou o chão, como em Wong e
            Reece.
          </li>
        </ul>
        <p>
          A resistência ao avanço não é um termo à parte. A pressão age na
          direção do raio da roda, então a frente do contato já empurra para
          trás.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">04</span>
          <h2>O solo bate com a conta?</h2>
        </div>
        <p className="sec-intro">
          Prendi uma roda num trilho, com afundamento e patinação impostos, e
          comparei o que a grade devolve com a integral das duas fórmulas sobre
          o arco de contato, feita sem a grade.
        </p>
        <p>
          <b>A carga vertical bate em 0,5 %</b> em todos os casos. A{' '}
          <b>tração sai abaixo da conta</b>, e melhora quando a célula diminui.
          Ou seja, o erro é da resolução da grade:
        </p>
        <h3>Tração líquida, em newtons</h3>
        <Tabela cab={['Afundamento', 'Patinação', 'Conta', 'Célula de 10 mm', 'Célula de 5 mm']} linhas={CELULA} />
        <p>
          Fiquei com 10 mm por causa do custo. O rover do simulador é, portanto,
          um pouco pessimista na tração. Com patinação de 5 % a tração é perto de
          zero e a comparação em porcentagem perde o sentido. Com 16 mm de
          afundamento até o sinal muda: −0,27 N na grade contra 0,15 N na conta.
        </p>
        <p>
          Outra conferência simples: parado, a soma das cargas nas seis rodas dá
          42,12 N na Lua e 255,06 N na Terra, igual a m·g. As rodas afundam de 6
          a 7 mm na Lua e de 20 a 23 mm na Terra.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">05</span>
          <h2>Até onde ele sobe</h2>
        </div>
        <p className="sec-intro">
          O limite depende de como o rover chega na rampa, e isso eu não
          esperava.
        </p>
        <Tabela cab={['Como começa', 'Lua', 'Terra']} linhas={LIMITES} />
        <p>
          Chegando do plano, ele entra na rampa andando. Largado parado, já
          começa dentro do próprio buraco. Por isso 17° não é "o máximo que ele
          sobe": é o máximo de onde ele sai sozinho, e muda em ±1° com o
          tamanho da célula. No limite, parar também custa caro: em 22° na Lua,
          depois de parar, ele só voltou a andar com 16 sub-passos, e com 8
          ficou preso.
        </p>
        <h3>Patinação na rampa, largado parado, 0,1 m/s (8 / 16 sub-passos)</h3>
        <Tabela cab={['Rampa', 'Lua', 'Terra']} linhas={RAMPA} />
        <p>
          Na Lua ele patina mais no mesmo ângulo, mas atola mais tarde. O peso
          cai seis vezes, e a coesão do solo não cai: ela não depende do peso,
          então na Lua representa uma parte maior da tração. Essa é a minha
          explicação. Não fiz o teste de zerar a coesão para confirmar.
        </p>
        <div className="shots-2">
          <Video src={videoRampa15} poster={posterRampa15} titulo="O rover subindo uma rampa de 15 graus na Lua">
            Rampa de 15° na Lua, chegando do plano.
          </Video>
          <Video src={videoRampa20} poster={posterRampa20} titulo="O rover subindo uma rampa de 20 graus na Lua, de perto">
            Rampa de 20° na Lua. A roda gira a 20 cm/s e o rover anda bem menos.
          </Video>
        </div>
        <h3>Degrau rígido, 0,1 m/s (8 / 16 sub-passos quando diferem)</h3>
        <Tabela cab={['Degrau', 'Lua', 'Terra']} linhas={DEGRAU} />
        <p>
          A roda tem 8,5 cm de raio, então o rover sobe pouco mais de meio raio
          de roda. Na Terra, 5 cm é caso de fronteira: muda com o número de
          sub-passos.
        </p>
        <p>
          <b>Correção de 28/12:</b> esta tabela dizia 8 cm. O Jolt arredonda a
          aresta das caixas com até 5 cm de raio, e o degrau é uma caixa. Para
          uma roda de 8,5 cm, isso é quase uma rampa. Agora a quina é viva.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">06</span>
          <h2>O que estes números não dizem</h2>
        </div>
        <ul>
          <li>
            <b>Não é uma previsão do Pragyan real.</b> O torque, a divisão da
            massa e os cursos são estimativas. O raio da roda é citado, mas não
            achei a fonte primária.
          </li>
          <li>
            <b>A velocidade é outra.</b> O Pragyan foi feito para 1 cm/s. O banco
            anda a 10 cm/s e a demo a 20 cm/s.
          </li>
          <li>
            <b>O solo é simplificado.</b> Ficaram de fora as garras da roda, o
            solo empurrado para os lados, o afundamento que cresce quando a roda
            patina e a mudança das constantes com a gravidade.
          </li>
          <li>
            <b>O terreno é inventado.</b> As crateras têm tamanhos plausíveis,
            mas não são um mapa da Lua.
          </li>
        </ul>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">07</span>
          <h2>Como rodar</h2>
        </div>
        <div className="code-block">
          <div className="fname">de gdjolt/</div>
          <pre>
            <code>{`godot --path demo lua.tscn                  # dirigir
./tools/build_probe.sh rover_probe          # compilar o banco
./build/tools/rover_probe celula            # solo contra a integral
./build/tools/rover_probe rampa --faixa=16,19,1
./build/tools/rover_probe degrau --gravity=9.81 --edge-radius=0`}</code>
          </pre>
        </div>
        <p>
          Na demo, <code>W</code>/<code>S</code> anda, <code>A</code>/<code>D</code>{' '}
          gira, <code>C</code> troca a câmera, <code>T</code> troca o terreno e{' '}
          <code>G</code> alterna entre Lua e Terra.
        </p>
      </section>

      <section className="refs">
        <div className="sec-head">
          <span className="sec-num">↗</span>
          <h2>Fontes</h2>
        </div>
        <div className="rgrp">
          <h3>Modelo 3D</h3>
          <a href={OMNILRS_URL} target="_blank" rel="noopener noreferrer">
            <span className="rd">OmniLRS · simulador de robótica lunar, BSD 3-Clause (malha do Pragyan e estimativas de massa, curso e torque)</span>
            <span className="rk">↗ github</span>
          </a>
        </div>
        <ul>
          <li>Iyer et al., <i>Current Science</i> 128, 2025: entre-eixos e largura.</li>
          <li>Carrier, <i>Lunar Soil Simulation and Trafficability Parameters</i>, LPI/USRA: solo de projeto do LRV.</li>
          <li>Wong e Reece: distribuição do escorregamento na borda da roda.</li>
        </ul>
      </section>
    </div>
  );
}
