import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

/**
 * Doc técnica · Dinâmica multicorpo · Sessão de 21/dez/2026.
 * Décima segunda entrada da frente: antes de trazer um rover, a física que vale
 * para ele — gravidade da Lua, motor com limite, patinação e uma conta de papel
 * para validar o banco.
 *
 * Fonte: gdjolt/tools/vehicle_probe.cpp (--gravity, --motor-torque,
 * --motor-free, --speed, coluna "slip méd", --show-slip),
 * gdjolt/src/car_rig.h e rocker_rig.h (curva DC e patinação, compartilhadas com
 * o Godot), propriedade `gravity` nos três nós e
 * gdjolt/tools/degrau_quasiestatico.py. Tabelas da saída do banco, 4 e 8
 * sub-passos; comandos em gh-pages/sources/README.md.
 *
 * Renderiza sob `.dossie .tecnica .mcorpo`, sem CSS próprio.
 */

const NSSDC_URL = 'https://nssdc.gsfc.nasa.gov/planetary/lunar/apollo_lrv.html';

// `--sweep --gravity=G`, atrito 1, motor como sempre. Inclinação máxima no
// degrau de 0,20 m (4 / 8 sub-passos) e o maior degrau que sobe (igual nos dois).
// [montagem, Terra incl., Lua incl., limite (Terra = Lua)]
const GRAV = [
  ['lumped', '4,48 / 4,45', '6,75 / 6,64', '0,50+ (atravessa)'],
  ['rocker', '0,10 / 0,24', '3,25 / 1,66', '0,30'],
  ['bogie', '0,03 / 0,05', '1,45 / 1,09', '0,45 (0,50 é a caixa)'],
  ['carro-caixa', '5,76 / 5,80', '10,64 / 10,66', '0,50+'],
  ['buggy', '7,97 / 8,01', '18,59 / 18,98', '0,50+'],
];

// O mesmo com `--friction=0.7`: maior degrau que sobe, 4 / 8 sub-passos.
const GRAV07 = [
  ['rocker', '0,30 / 0,30', '0,30 / 0,25'],
  ['bogie', '0,35 / 0,30*', '0,30 / 0,30'],
  ['carro-caixa', '0,30 / 0,30', '0,35 / 0,35'],
  ['buggy', '0,35 / 0,35', '0,50+ / 0,50+'],
];

// `--sweep --motor-torque=T --motor-free=3.0 [--gravity=1.62]`, atrito 1.
// Maior degrau que sobe, 4 / 8 sub-passos. T em N·m por roda.
// [motor, rocker, bogie, carro, buggy]
const MOTOR_TERRA = [
  ['constante 30 000', '0,30', '0,45', '0,50+', '0,50+'],
  ['DC 2 200', '0,30', '0,45', '0,50+', '0,50+'],
  ['DC 1 100', '0,30', '0,45', '0,35', '0,35'],
  ['DC 550', '0,20', '0,40', '0,25', '0,25'],
];
const MOTOR_LUA = [
  ['DC 550', '0,25–0,35 †', '0,45', '0,50+', '0,50+'],
  ['DC 183', '0,30', '0,45', '0,35 / 0,50+', '0,40 / 0,50+'],
  ['DC 92', '0,25 / 0,20', '0,30 / 0,25', '0,25', '0,25'],
];

// Patinação média (`slip méd` do resumo), atrito 1, motor como sempre.
// [degrau, Terra rocker/bogie/carro/buggy, Lua idem] — 4 sub-passos (8 igual
// a ±0,02, a maior diferença é o rocker a 0,30 m na Lua: 0,38 / 0,44).
const SLIP = [
  ['chão plano', '0,01 · 0,01 · 0,01 · 0,01', '0,05 · 0,05 · 0,05 · 0,05'],
  ['0,20 m', '0,04 · 0,04 · 0,02 · 0,02', '0,18 · 0,18 · 0,11 · 0,10'],
  ['0,30 m', '0,15 · 0,08 · 0,05 · 0,04', '0,38 · 0,18 · 0,20 · 0,13'],
];

// Validação: `degrau_quasiestatico.py` contra `--sweep --rig=carro,buggy
// --speed=0.1 --steps=7200 --sweep-inc=1`, 4 / 8 sub-passos.
// [mu, carro conta, carro banco, buggy conta, buggy banco]
const VALIDA = [
  ['0,4', '0,072', '0,08 / 0,08', '0,078', '0,08 / 0,08'],
  ['0,6', '0,135', '0,16 / 0,16', '0,143', '0,17 / 0,17'],
  ['0,8', '0,199', '0,25 / 0,25', '0,208', '0,26 / 0,25'],
  ['1,0', '0,258', '0,31 / 0,31', '0,269', '0,32 / 0,32'],
];

// μ que a conta precisaria para dar o degrau do banco (bisseção no próprio
// degrau_quasiestatico.py): [μ configurado, carro, buggy].
const MU_EFETIVO = [
  ['0,4', '0,43 (+7%)', '0,41 (+2%)'],
  ['0,6', '0,68 (+13%)', '0,68 (+14%)'],
  ['0,8', '0,97 (+22%)', '0,93 (+17%)'],
  ['1,0', '1,09 (+9%)', '1,18 (+18%)'],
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
            <tr key={l[0]}>
              {l.map((v, i) => (
                <td key={i} className={i === 0 ? undefined : 'mono'}>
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

export default function DossieLua() {
  const buggyHref = useBaseUrl('/docs/multicorpo/buggy');
  const bogieHref = useBaseUrl('/docs/multicorpo/rocker-bogie');

  return (
    <div className="dossie tecnica mcorpo">
      {/* faixa de telemetria */}
      <div className="telemetry-strip">
        <span>
          <span className="dot" />
          sessão · 21 dez
        </span>
        <span>
          modo · <b>física antes do rover</b>
        </span>
        <span>
          gravidade · <b>1,62 m/s²</b>
        </span>
        <span>
          código · <b>vehicle_probe · degrau_quasiestatico.py</b>
        </span>
        <span>
          estado · <b>medido e validado</b>
        </span>
      </div>

      {/* hero */}
      <header className="hero-block">
        <div className="eyebrow">Multicorpo de verdade · o simulador vai para a Lua</div>
        <h1>
          O carro <span className="accent">na Lua</span>.
        </h1>
        <p className="lede">
          O alvo do projeto é um rover lunar. Antes de procurar um, perguntei
          quanto realismo ainda falta no carro. A resposta foi que o carro em si
          rende pouco: pneu, diferencial e esterço são coisas de carro de
          asfalto, e um rover não tem nenhuma delas. Então fiz só o que vale
          para o rover também: a <b>gravidade da Lua</b>, um <b>motor com
          limite</b>, a medida de <b>patinação</b> e uma <b>conta de papel</b>{' '}
          para conferir se o banco está certo.
        </p>

        <div className="callout" style={{marginTop: 22}}>
          <b>O resultado em uma linha:</b> com o motor de sempre, que é forte
          demais, a Lua não muda quem sobe o quê com μ = 1. Mas o carro
          inclina quase o dobro e as rodas patinam 4 a 5 vezes mais. Com um
          motor de verdade, a gravidade passa a decidir: o motor de 550 N·m
          que na Terra sobe 0,25 m sobe 0,50 m na Lua. E a conta de papel
          bate com o banco a 1 cm com atrito baixo. Com atrito alto, o banco
          sobe alguns centímetros a mais, e isso ainda está em aberto.
        </div>

        <div className="hero-meta">
          <span>
            a entrada anterior · <a href={buggyHref}>Um buggy de verdade</a>
          </span>
        </div>
      </header>

      {/* 01 · gravidade */}
      <section>
        <div className="sec-head">
          <span className="sec-num">01</span>
          <h2>A gravidade da Lua</h2>
        </div>
        <p className="sec-intro">
          Até aqui ninguém chamava <code>SetGravity</code>, então o Jolt usava
          os 9,81 m/s² da Terra. Agora o banco tem <code>--gravity</code>, e os
          três nós do Godot têm a propriedade <code>gravity</code>. O padrão
          continua 9,81, e o portão de referência dá os mesmos números de antes.
        </p>
        <p>
          A mola do carro é definida em hertz (1,5 Hz), então a rigidez não
          depende do peso, e o quanto ela afunda parada é g/ω². Na Terra são
          11,0 cm e na Lua 1,8 cm. No Godot deu 10,9 e 1,8 cm. Isso é física,
          não erro: na Lua o carro roda mais "alto" na mola.
        </p>

        <h3>Inclinação no degrau de 0,20 m e limite, atrito 1 (4 / 8 sub-passos)</h3>
        <Tabela
          cab={['Montagem', 'Terra · incl. (°)', 'Lua · incl. (°)', 'Maior degrau (Terra = Lua)']}
          linhas={GRAV}
        />
        <p>
          <b>Os limites não mudam, e a conta explica por quê.</b> Com o motor
          de sempre, quem decide se a roda sobe é o atrito, e na Lua o atrito e
          o peso caem juntos, na mesma proporção. O que muda é o
          comportamento:
        </p>
        <ul>
          <li>
            <b>Inclina quase o dobro.</b> O buggy vai de 8° para 19°. A minha
            explicação, que não testei à parte: o carro chega ao degrau na
            mesma velocidade, mas pesa 6 vezes menos, então o tranco do choque,
            comparado ao peso, fica bem maior e o carro pula.
          </li>
          <li>
            <b>Demora mais para atravessar.</b> A maior aceleração que o atrito
            permite é μ·g. Na Lua é 1,62 m/s², e o carro leva cerca de 1 s para
            chegar a 1,5 m/s, contra 0,15 s na Terra.
          </li>
        </ul>

        <h3>Com μ = 0,7, maior degrau que sobe (4 / 8 sub-passos)</h3>
        <Tabela cab={['Montagem', 'Terra', 'Lua']} linhas={GRAV07} />
        <p>
          Com atrito menor a Lua ajuda os carros: o buggy passa a subir todos
          os degraus, porque o pulo leva a roda por cima da quina. No rocker e
          no bogie ela não ajuda, e às vezes atrapalha. * O bogie na Terra com
          8 sub-passos para em 0,30 m, mas sobe 0,40 m: perto do limite, o
          resultado oscila.
        </p>
      </section>

      {/* 02 · motor */}
      <section>
        <div className="sec-head">
          <span className="sec-num">02</span>
          <h2>Um motor que não é infinito</h2>
        </div>
        <p className="sec-intro">
          O motor de sempre tem 30 000 N·m por roda, um número herdado e sem
          fonte. É 27 vezes o que a roda precisa para levantar a parte dela do
          peso do carro na Terra, e por isso o motor nunca foi o limite. Agora
          ele pode ser um motor DC: o torque é máximo com a roda parada e cai
          em linha reta até zero numa velocidade de borda escolhida
          (<code>--motor-torque</code> e <code>--motor-free</code>; usei
          3 m/s, o dobro da velocidade de cruzeiro).
        </p>
        <div className="callout amber" style={{marginTop: 14}}>
          <b>Sem número de rover real, por enquanto.</b> Procurei o motor do
          LRV, o carro lunar da Apollo. A NASA dá 0,25 hp por roda, 10 000 rpm
          e redução 80:1, mas não dá o torque parado, que é o número que esta
          curva usa. Então a tabela abaixo é uma varredura de torques, não o
          motor de um veículo de verdade.
        </div>
        <p>
          Para ler os torques: o "peso × raio" de cada roda do carro é
          1 104 N·m na Terra e 182 N·m na Lua. Serve de régua: com esse
          torque, a roda empurra o chão com uma força igual ao peso que ela
          carrega.
        </p>

        <h3>Terra, atrito 1: maior degrau que sobe (4 e 8 sub-passos iguais)</h3>
        <Tabela cab={['Motor (N·m por roda)', 'rocker', 'bogie', 'carro', 'buggy']} linhas={MOTOR_TERRA} />
        <h3>Lua, atrito 1 (4 / 8 sub-passos quando diferem)</h3>
        <Tabela cab={['Motor (N·m por roda)', 'rocker', 'bogie', 'carro', 'buggy']} linhas={MOTOR_LUA} />
        <ul>
          <li>
            <b>Com motor de verdade, a gravidade decide.</b> O motor de 550 N·m
            leva o carro a 0,25 m na Terra e a 0,50 m na Lua.
          </li>
          <li>
            <b>O que importa é o torque dividido pelo peso.</b> Na Lua, o motor
            seis vezes menor (92 N·m) leva o carro e o buggy aos mesmos
            0,25 m da Terra com 550 N·m. O bogie não segue essa regra tão bem
            (0,25–0,30 na Lua contra 0,40 na Terra).
          </li>
          <li>
            <b>O bogie é o que mais aguenta motor fraco</b>, mas a comparação
            não é justa: ele tem 6 motores e os outros têm 4. Com o mesmo
            torque por roda, ele tem 1,5 vez mais torque no total.
          </li>
          <li>
            † O rocker na Lua é caótico: ele sobe degraus isolados acima do
            limite (0,35, 0,40, 0,45 m), e isso muda com o número de
            sub-passos. Não publico um limite único para ele na Lua.
          </li>
        </ul>
      </section>

      {/* 03 · patinação */}
      <section>
        <div className="sec-head">
          <span className="sec-num">03</span>
          <h2>Quanto a roda patina</h2>
        </div>
        <p className="sec-intro">
          Para um rover, a medida principal é a <b>patinação</b> (slip): o
          quanto a roda gira sem o veículo andar. Ela é 1 − v / (ω·r): 0 quer
          dizer que a roda rola sem escorregar, e 1 que ela gira sem sair do
          lugar. O banco agora mede a média das rodas durante a manobra. Isso
          não muda a física, só mede, e deixa o banco pronto para quando o
          modelo de solo chegar, porque no solo de verdade a tração depende da
          patinação.
        </p>
        <h3>Patinação média, atrito 1 (rocker · bogie · carro · buggy)</h3>
        <Tabela cab={['Degrau', 'Terra', 'Lua']} linhas={SLIP} />
        <p>
          Na Lua a roda patina <b>4 a 5 vezes mais</b>. Mesmo no chão plano dá
          5%, que vem do arranque: o motor gira a roda na hora, e o carro só
          consegue acelerar a μ·g. No degrau, o rocker é quem mais patina,
          porque é o que mais briga com a face. É o mesmo que o limite dele já
          mostrava.
        </p>
      </section>

      {/* 04 · validação */}
      <section>
        <div className="sec-head">
          <span className="sec-num">04</span>
          <h2>A conta de papel bate com o banco?</h2>
        </div>
        <p className="sec-intro">
          Escrevi a conta clássica do degrau para um 4×4 (
          <code>tools/degrau_quasiestatico.py</code>). Ela vê o carro de lado:
          rodas rígidas, atrito μ, torque à vontade, parado em equilíbrio.
          Ela resolve duas fases, a roda da frente contra o degrau e depois a
          de trás, e o limite é a pior das duas.
        </p>
        <p>
          Na primeira comparação, a 1,5 m/s, o banco subia bem mais que a
          conta (0,30 contra 0,17 m com μ = 0,7). A telemetria mostrou duas
          coisas. Primeiro, quem trava é sempre a <b>roda de trás</b>, com a da
          frente já em cima. Segundo, a conta é parada, e o carro chega com
          embalo. Diminuindo a velocidade, o limite do banco desce e, abaixo
          de 0,1 m/s, para de mudar. Com μ = 0,4, por exemplo, o carro sobe
          0,08 m e não sobe 0,09 tanto a 0,1 quanto a 0,05 m/s.
        </p>
        <h3>Maior degrau: conta × banco a 0,1 m/s (4 / 8 sub-passos)</h3>
        <Tabela cab={['μ', 'carro · conta', 'carro · banco', 'buggy · conta', 'buggy · banco']} linhas={VALIDA} />
        <p>
          A resolução do banco é de 1 cm. Com 0,05 m/s os limites são os
          mesmos (conferi em μ = 0,4, 0,6 e 1,0), então o que sobra não é
          embalo.
        </p>
        <p>
          <b>Com atrito baixo, a conta e o banco concordam a 1 cm. Com
          atrito alto, o banco sobe mais</b>, de 2,5 a 5 cm a mais. Uma forma
          de medir a diferença: que atrito a conta precisaria ter para dar o
          degrau do banco?
        </p>
        <Tabela cab={['μ no banco', 'μ que a conta precisaria · carro', 'idem · buggy']} linhas={MU_EFETIVO} />
        <p>
          O banco se comporta como se tivesse de 2 a 22% mais atrito do que o
          configurado. Ainda não sei por quê. As duas explicações que eu vejo:
          a conta simplifica demais (ela é em 2D, sem mola, e com o carro
          inclinado só pela geometria), ou o Jolt entrega mais atrito na
          quina do que μ. O Jolt limita o atrito usando a força normal da
          iteração anterior do solver, e isso pode passar do limite em
          contatos que mudam rápido. <b>O teste que separa as duas é uma roda
          sozinha contra o degrau</b>, porque para ela a conta é exata:
          h = r·(1 − 1/√(1 + μ²)).
        </p>
        <p>
          Também errei na primeira versão da conta, e foi a telemetria que
          mostrou. Num degrau mais alto que o raio, a roda não encosta na
          quina: encosta na <b>parede</b>, na altura do próprio centro. A
          conta agora trata esse caso.
        </p>
      </section>

      {/* 05 · ressalvas */}
      <section>
        <div className="sec-head">
          <span className="sec-num">05</span>
          <h2>O que estes números não dizem</h2>
        </div>
        <ul>
          <li>
            <b>Não é um veículo lunar.</b> É o mesmo carro de 1 500 kg com a
            gravidade trocada. A massa, a mola e a velocidade de 1,5 m/s não
            vêm de nada que tenha ido à Lua.
          </li>
          <li>
            <b>O chão continua sendo concreto.</b> Regolito afunda e cede, e
            isso é o modelo de solo, que fica para depois. Com μ fixo, o "na
            Lua" aqui é só a gravidade.
          </li>
          <li>
            <b>A caixa do chassi ainda trava o rocker e o bogie em 0,50 m</b>{' '}
            (ver <a href={bogieHref}>a correção do bogie</a>), então "0,45" na
            coluna do bogie é o teto da caixa, não do mecanismo.
          </li>
          <li>
            <b>O lumped não mudou de motor.</b> Ele usa o motor da
            VehicleConstraint, e as flags de motor não mexem nele.
          </li>
        </ul>
      </section>

      {/* fontes */}
      <section className="refs">
        <div className="sec-head">
          <span className="sec-num">↗</span>
          <h2>Fontes</h2>
        </div>
        <div className="rgrp">
          <h4>O carro lunar da Apollo</h4>
          <a href={NSSDC_URL} target="_blank" rel="noopener noreferrer">
            <span className="rd">
              NASA NSSDC · The Apollo Lunar Roving Vehicle (massa, rodas, motor de 0,25 hp e redução 80:1)
            </span>
            <span className="rk">↗ nasa</span>
          </a>
        </div>
      </section>
    </div>
  );
}
