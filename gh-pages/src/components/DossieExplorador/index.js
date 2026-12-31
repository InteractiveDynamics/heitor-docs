import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

import R from './resumo.json';
// file-loader explícito: o Docusaurus transformaria cada SVG num componente e
// poria os milhares de pontos dentro do HTML da página.
import svgSensibilidade from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/sensibilidade.svg';
import svgSobra from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/sensibilidade-motor-de-sobra.svg';
import svgTorque from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/torque.svg';
import svgDispersao from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/dispersao.svg';
import svgFrenteRampa from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/frente-rampa.svg';
import svgFrenteDegrau from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/frente-degrau.svg';
import svgSolo from '!!file-loader?name=assets/images/[name]-[contenthash].[ext]!./img/solo.svg';

/**
 * Doc técnica · Dinâmica multicorpo · Sessão de 27/dez/2026.
 * Décima terceira entrada: varredura de projetos de rover, com sensibilidade e
 * frente de Pareto.
 *
 * As tabelas de resultado e os gráficos saem de resumo.json e img/*.svg, que
 * gdjolt/tools/explorador/graficos.py escreve a partir de dados/*.csv. Não
 * editar esses arquivos à mão. Comandos em gh-pages/sources/README.md.
 */

const n = (v, casas = 2) =>
  Number(v.toFixed(casas)).toString().replace('.', ',').replace('-', '−');
const graus = (v) => (v < 0 ? 'não anda' : `${n(v)}°`);

const PARAMETROS = [
  ['Raio da roda', '5 a 15 cm', '8,5 cm', 'faixa do RoverDevKit (até 20 cm), cortada no raio do Yutu-2'],
  ['Largura da roda', '4 a 15 cm', '6,9 cm', 'faixa do RoverDevKit; acima de 15 cm a roda entra no braço'],
  ['Massa total', '10 a 50 kg', '26 kg', 'classe de rover do RoverDevKit'],
  ['Entre-eixos', '45 a 100 cm', '68 cm', 'dentro da faixa do RoverDevKit'],
  ['Centro de massa, acima dos eixos', '5 a 25 cm', '14,1 cm', 'suposição minha, em volta do valor calculado'],
  ['Torque máximo por roda', '0,1 a 20 N·m', '10 N·m', 'dentro da faixa do RoverDevKit; sorteio em escala log'],
];

const ORIGEM = [
  ['Subir ou não a rampa e o degrau', 'medido', 'rover_probe, uma simulação por caso'],
  ['Solo B, e os outros quatro', 'com fonte', 'Carrier, LPI/USRA: projeto do LRV'],
  ['Entre-eixos e massa do Pragyan', 'com fonte', 'Iyer et al., 2025, e ISRO'],
  ['Massa da roda', 'suposição', 'cresce com raio × largura, a partir de 0,75 kg (estimativa do OmniLRS)'],
  ['Massa do motor', 'suposição', 'não cresce com o torque: motor forte sai barato demais aqui'],
  ['Rodas até 40 % da massa', 'suposição', 'corte meu, para recusar projeto que é quase só roda'],
  ['“Sobe a rampa”', 'suposição', 'avançar 5 cm em 10 s, ou 5 % do que a roda gira'],
  ['Atrito roda–degrau 0,6', 'suposição', 'sem fonte, o mesmo do dossiê do Pragyan'],
];

function Tabela({cab, linhas, texto = []}) {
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
                <td key={i} className={i === 0 ? undefined : texto.includes(i) ? 'fonte' : 'mono'}>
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

function Grafico({src, alt, w = 900, h, children}) {
  return (
    <figure className="shot">
      {/* em tela estreita o gráfico rola de lado, em vez de encolher até sumir a letra */}
      <div style={{overflowX: 'auto'}}>
        <a href={src} target="_blank" rel="noopener noreferrer" style={{display: 'block', minWidth: 640}}>
          <img src={src} alt={alt} width={w} height={h} loading="lazy" style={{width: '100%', height: 'auto'}} />
        </a>
      </div>
      <figcaption>{children} Abra o gráfico para ver os números de cada ponto.</figcaption>
    </figure>
  );
}

const cm = (v) => (v < 1 ? 'não sobe' : `${n(v)} cm`);
const projeto = (l) => [
  l.id,
  `${n(100 * l.raio, 1)} × ${n(100 * l.largura, 1)} cm`,
  `${n(l.massa, 1)} kg`,
  `${n(l.entre_eixos)} m`,
  `${n(l.torque)} N·m`,
  graus(l.rampa_lua),
  graus(l.rampa_terra),
  cm(l.degrau_lua),
  cm(l.degrau_terra),
];
const CAB_PROJETO = ['Projeto', 'Roda (raio × largura)', 'Massa', 'Entre-eixos', 'Torque', 'Rampa Lua', 'Rampa Terra', 'Degrau Lua', 'Degrau Terra'];
const prcc = (v) => `${n(v[0])} (${n(v[1])} a ${n(v[2])})`;
const NOMES = {raio: 'Raio', largura: 'Largura', massa: 'Massa', entre_eixos: 'Entre-eixos', cm: 'Altura do centro de massa', torque: 'Torque'};

const SAIDAS = [
  ['rampa_lua', 'Rampa na Lua', '°'],
  ['rampa_terra', 'Rampa na Terra', '°'],
  ['degrau_lua', 'Degrau na Lua', ' cm'],
  ['degrau_terra', 'Degrau na Terra', ' cm'],
];
const sinal = (v) => (v > 0 ? `+${n(v)}` : n(v));

// O projeto melhor que o Pragyan em tudo que também está na frente da rampa.
const EQUILIBRIO = R.melhores_que_pragyan.find((l) => R.frentes.rampa_lua.some((f) => f.id === l.id));

const TETO_RAMPA = 35; // o maior ângulo que varrer.py testa
const SOLOS = ['A', 'A1', 'B', 'C', 'C1'];
const SOLO_IDS = [...new Set(R.solo.map((l) => l.id))];
const rampaNoSolo = (id, solo, corpo) => {
  const v = R.solo.find((l) => l.id === id && l.solo === solo && l.corpo === corpo).rampa;
  return v >= TETO_RAMPA ? `${n(v)}° ou mais` : graus(v);
};

const SOBRA = R.sensibilidade_motor_de_sobra;

export default function DossieExplorador() {
  const pragyanHref = useBaseUrl('/docs/multicorpo/pragyan');
  const validacaoHref = useBaseUrl('/docs/multicorpo/validacao-solo');

  return (
    <div className="dossie tecnica mcorpo">
      <header className="hero-block">
        <div className="eyebrow">Multicorpo de verdade · projeto do rover</div>
        <h1>Que rover sobe mais?</h1>
        <p className="lede">
          Até aqui eu media um rover só, o Pragyan. Agora o banco recebe o
          projeto por fora, e eu sorteei centenas de rovers com a mesma
          arquitetura para ver <b>quais sobem mais com menos massa e menos
          torque</b>.
        </p>
        <div className="telemetry-strip">
          <span>sessão · 27 dez</span>
          <span>
            projetos · <b>{R.validos} válidos de {R.medidos}</b>
          </span>
          <span>
            corpos · <b>Lua e Terra</b>
          </span>
          <span>
            código · <b>tools/explorador</b>
          </span>
        </div>
      </header>

      <div className="callout">
        <b>Em uma linha:</b> o que mais ajuda é o raio da roda, desde que o motor
        aguente. O melhor equilíbrio da amostra é o <b>{EQUILIBRIO.id}</b>: roda
        de {n(100 * EQUILIBRIO.raio, 1)} cm de raio, {n(EQUILIBRIO.massa, 1)} kg e{' '}
        {n(EQUILIBRIO.torque, 1)} N·m por roda. Ele sobe{' '}
        {graus(EQUILIBRIO.rampa_lua)} na Lua e {graus(EQUILIBRIO.rampa_terra)} na
        Terra. O Pragyan, com {n(R.pragyan.massa)} kg e {n(R.pragyan.torque)}{' '}
        N·m, sobe {graus(R.pragyan.rampa_lua)} e {graus(R.pragyan.rampa_terra)}{' '}
        na mesma conta.
      </div>

      <div className="callout">
        <b>Antes de usar um número daqui:</b> a literatura aponta erro da conta
        de Bekker em rodas com menos de uns 50 cm de diâmetro e uns 45 N de
        carga. Todas as rodas desta página são menores que isso. A página
        compara projetos dentro do mesmo modelo. Ela não prevê um rover real.
        Em 31/12 comparei o solo com três ensaios publicados, e os erros são
        grandes: <a href={validacaoHref}>O nosso solo bate com ensaios?</a>
      </div>

      <div className="callout">
        <b>Correção de 28/12:</b> as alturas de degrau desta página caíram. O Jolt
        arredonda a aresta das caixas com até 5 cm de raio, e o degrau é uma
        caixa. Refiz os {R.medidos} projetos e o Pragyan com quina viva: na Lua, a
        mediana foi de 8 para {n(R.distribuicao.degrau_lua.mediana)} cm, e o
        Pragyan, de 9 para {n(R.pragyan.degrau_lua)} cm. A ordem entre os projetos quase não
        mudou (Spearman de 0,98). As rampas são as mesmas.
      </div>
      <div className="hero-meta">
        <span>
          a entrada anterior · <a href={pragyanHref}>Um rover num chão que afunda</a>
        </span>
      </div>

      <section>
        <div className="sec-head">
          <span className="sec-num">01</span>
          <h2>O que varia e o que fica fixo</h2>
        </div>
        <p className="sec-intro">
          Todos os rovers têm seis rodas, rocker-bogie e barra diferencial, como
          o Pragyan. Mudam seis coisas:
        </p>
        <Tabela cab={['Parâmetro', 'Faixa', 'Pragyan', 'De onde vem a faixa']} linhas={PARAMETROS} texto={[3]} />
        <p>
          O sorteio é um hipercubo latino com semente fixa: cada parâmetro é
          dividido em fatias iguais e cada fatia recebe um ponto. Projeto com
          rodas acima de 40 % da massa, ou com rodas vizinhas a menos de 2 cm,
          sai antes de simular.
        </p>
        <p>
          Cada projeto faz, na Lua e na Terra, a rampa <b>largado parado</b>, de
          1° em 1°, e o degrau rígido de quina viva, de 1 em 1 cm, sempre a 0,1 m/s. O solo é
          o mesmo para todos, o solo B do dossiê do Pragyan.
        </p>
        <h3>O que é medido, o que tem fonte e o que é suposição</h3>
        <Tabela cab={['Item', 'Tipo', 'Detalhe']} linhas={ORIGEM} texto={[2]} />
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">02</span>
          <h2>Primeiro o motor</h2>
        </div>
        <p className="sec-intro">
          Torque sozinho não diz nada: 1 N·m sobra num rover leve na Lua e falta
          num pesado na Terra. Dividi o torque pelo peso que cada roda carrega
          vezes o raio dela.
        </p>
        <div className="formula">
          τ* = T / (m · g / 6 · r)
          <small>torque relativo: 1 é o torque que levantaria o peso da roda na ponta do raio</small>
        </div>
        <Grafico src={svgTorque} h={430} alt="Rampa máxima contra o torque relativo: cresce até o joelho e depois para de depender do motor">
          Rampa máxima contra o torque relativo, Lua e Terra juntas.
        </Grafico>
        <p>
          Abaixo de uns 0,3 o rover quase não sobe nada. A partir de{' '}
          <b>{n(R.joelho_torque)}</b> mais torque não ajuda: quem limita é o
          solo. Na amostra, {R.nao_anda.terra} dos {R.validos} projetos não
          andam nem no plano na Terra, contra {R.nao_anda.lua} na Lua. O joelho
          é o ponto em que a correlação entre torque e rampa cai abaixo de 0,1;
          esse corte é meu.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">03</span>
          <h2>Depois a roda</h2>
        </div>
        <p className="sec-intro">
          Para saber quanto cada parâmetro pesa, usei a correlação parcial de
          postos (PRCC). Ela vai de −1 a +1 e já desconta o efeito dos outros
          cinco.
        </p>
        <Grafico src={svgSensibilidade} h={520} alt="Correlação de cada parâmetro com rampa e degrau, em todos os projetos válidos">
          Todos os projetos válidos. O traço é o intervalo de 95 %.
        </Grafico>
        <p>
          Com todos juntos, a falta de motor esconde o resto, principalmente na
          Terra. Então repeti a conta só com quem tem motor de sobra (τ* de 1
          para cima):
        </p>
        <Grafico src={svgSobra} h={520} alt="Correlação de cada parâmetro com rampa e degrau, só entre projetos com motor de sobra">
          Só projetos com motor de sobra.
        </Grafico>
        <Tabela
          cab={['Motor de sobra', ...SAIDAS.map(([k, t]) => `${t} (${SOBRA[k].n})`)]}
          linhas={Object.keys(NOMES).map((p) => [NOMES[p], ...SAIDAS.map(([k]) => prcc(SOBRA[k][p]))])}
        />
        <p>Com motor de sobra, sobram quatro coisas para dizer:</p>
        <ul>
          <li>
            <b>O raio manda em tudo</b>, rampa e degrau, na Lua e na Terra. A
            correlação passa de 0,9 nas quatro medidas.
          </li>
          <li>
            <b>Largura ajuda e massa atrapalha</b>, com menos força. Roda larga
            também pesa mais nesta conta, e o PRCC já desconta isso.
          </li>
          <li>
            <b>Entre-eixos curto sobe um pouco mais de rampa.</b> O efeito é
            moderado e eu não sei explicar a causa. No degrau ele não aparece.
          </li>
          <li>
            <b>A altura do centro de massa quase não conta.</b> Nenhum projeto
            tombou no limite dele. Nas quatro medidas, o intervalo passa pelo
            zero.
          </li>
        </ul>
        <Grafico src={svgDispersao} h={600} alt="Rampa máxima contra cada um dos seis parâmetros, Lua e Terra">
          Os dados crus por trás da correlação: um quadro por parâmetro.
        </Grafico>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">04</span>
          <h2>A frente de Pareto</h2>
        </div>
        <p className="sec-intro">
          Está na frente o projeto que nenhum outro supera ao mesmo tempo em
          capacidade, massa e torque. Não existe um vencedor, existe uma lista de
          trocas.
        </p>
        <Grafico src={svgFrenteRampa} h={440} alt="Rampa máxima na Lua contra massa e contra torque, com a frente de Pareto em destaque">
          Rampa na Lua contra massa e torque.
        </Grafico>
        <Tabela cab={CAB_PROJETO} linhas={R.frentes.rampa_lua.map(projeto)} />
        <p>
          A busca anda de 1° em 1°, então diferença de 1° é ruído. Se eu tirar 1°
          de um projeto por vez, só estes continuam na frente:{' '}
          <b>{R.firmes.rampa_lua.join(', ')}</b>.
        </p>
        <Grafico src={svgFrenteDegrau} h={440} alt="Degrau máximo na Lua contra massa e contra torque, com a frente de Pareto em destaque">
          Degrau na Lua contra massa e torque. Aqui continuam na frente com 1 cm a
          menos: {R.firmes.degrau_lua.join(', ')}.
        </Grafico>
        <p>
          O degrau acompanha a roda: a mediana na Lua é{' '}
          {n(R.degrau_em_raios.lua.mediana)} raio, e o melhor projeto sobe{' '}
          {n(R.degrau_em_raios.lua.max)}.
        </p>
        <h3>Quem é melhor que o Pragyan em tudo</h3>
        <p>
          Estes não perdem dele em nenhuma das quatro medidas, e não têm mais
          massa nem mais torque. O Pragyan está na primeira linha:
        </p>
        <Tabela cab={CAB_PROJETO} linhas={[R.pragyan, ...R.melhores_que_pragyan].map(projeto)} />
        <p>
          Isso não quer dizer que o Pragyan foi mal projetado. O torque dele, 10
          N·m, é estimativa do OmniLRS, e roda maior ocupa espaço no módulo de
          pouso, custo que esta conta não vê.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">05</span>
          <h2>E se o solo for outro?</h2>
        </div>
        <p className="sec-intro">
          Repeti a rampa nos cinco solos usados no projeto do carro lunar da
          Apollo, com o Pragyan, quatro projetos espalhados pela frente e o{' '}
          {EQUILIBRIO.id}.
        </p>
        <Tabela
          cab={['Projeto', ...SOLOS.map((k) => `Solo ${k}`)]}
          linhas={SOLO_IDS.map((id) => [id, ...SOLOS.map((k) => `${rampaNoSolo(id, k, 'lua')} / ${rampaNoSolo(id, k, 'terra')}`)])}
        />
        <p>Rampa máxima, Lua / Terra. O solo B é o do resto da página.</p>
        <p>
          <b>O solo pesa mais que o projeto.</b> O mesmo Pragyan vai de 10° a 28°
          na Lua só trocando o chão. E a ordem muda: no solo B o p207 sobe 8° a
          mais que ele, no C1 os dois empatam dentro do erro.
        </p>
        <p>
          O {EQUILIBRIO.id} é o que se sustenta: ele sobe mais que o Pragyan nos
          cinco solos, na Lua e na Terra.
        </p>
        <Grafico src={svgSolo} h={478} alt="Rampa máxima do Pragyan nos cinco solos e com cada parâmetro do solo B mudado sozinho">
          Só o Pragyan: os cinco solos e, abaixo, cada parâmetro do solo B mudado
          sozinho.
        </Grafico>
        <p>
          Dos quatro parâmetros, <b>K</b> é o que mais mexe com o Pragyan na Lua:
          de 23° para 13°. Na Terra ele empata com φ, 7° cada um. K diz quanto a roda precisa escorregar até a tração
          encher. É o primeiro número a pedir se aparecer um solo medido.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">06</span>
          <h2>Dá para confiar na conta?</h2>
        </div>
        <p className="sec-intro">
          Refiz projetos inteiros mudando só a conta: célula do solo pela metade,
          o dobro de sub-passos e o dobro de iterações do solver.
        </p>
        <Tabela
          cab={['O que mudou', 'Projetos', ...SAIDAS.map(([, t]) => t)]}
          linhas={Object.entries(R.convergencia).map(([m, c]) => [
            m,
            String(c.projetos),
            ...SAIDAS.map(([k, , u]) => `${sinal(c[k].min)} a ${sinal(c[k].max)}${u} (${c[k].com_capacidade})`),
          ])}
        />
        <p>
          Menor e maior mudança em relação à varredura. Entre parênteses, quantos
          desses projetos sobem alguma coisa: os outros dão zero sem provar nada.
        </p>
        <p>
          Nada passou de 1° ou 1 cm, que é o passo da busca. Então a conta está
          resolvida, <b>mas só para os números</b>: isso não prova que o solo
          simples descreve um solo de verdade.
        </p>
        <p>
          A busca supõe que quem não sobe uma rampa também não sobe uma mais
          íngreme. Testei em cinco projetos, com todos os valores em volta do
          limite: {R.monotonia.casos} casos, {R.monotonia.contradizem}{' '}
          contradições.
        </p>
        <p>
          O solver é um cuidado para quem for repetir. Com as 10 iterações do
          banco, alguns rovers de roda grande explodem parados. Aqui usei 160. No
          Pragyan o resultado quase não muda.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">07</span>
          <h2>O que ficou de fora</h2>
        </div>
        <h3>Projetos descartados</h3>
        <Tabela cab={['Motivo', 'Projetos']} linhas={Object.entries(R.descartados).map(([m, q]) => [m, String(q)])} />
        <ul>
          <li>
            <b>Motor forte é de graça.</b> A massa do motor não cresce com o
            torque. Com ela, a ponta forte da frente ficaria mais pesada.
          </li>
          <li>
            <b>A massa da roda é uma regra minha.</b> Se a roda grande real for
            mais pesada que raio × largura, a vantagem dela diminui.
          </li>
          <li>
            <b>Só larguei parado.</b> No dossiê do Pragyan, chegar embalado
            valeu 5° na Lua. Aqui não medi isso.
          </li>
          <li>
            <b>O solo continua simples.</b> Não tem garras, nem solo empurrado
            para os lados, nem correção para roda pequena.
          </li>
        </ul>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">08</span>
          <h2>Como rodar</h2>
        </div>
        <div className="code-block">
          <div className="fname">de gdjolt/</div>
          <pre>
            <code>{`python3 tools/explorador/varrer.py       # refaz a varredura; retoma se parar
python3 tools/explorador/varrer.py --fase=degrau   # refaz só os degraus
python3 tools/explorador/graficos.py     # refaz análise, tabelas e gráficos
./build/tools/rover_probe rampa --json --faixa=20,20,1 --roda-raio=0.13 --iteracoes=160`}</code>
          </pre>
        </div>
      </section>

      <section className="refs">
        <div className="sec-head">
          <span className="sec-num">↗</span>
          <h2>Fontes</h2>
        </div>
        <div className="rgrp">
          <h3>Faixas de projeto</h3>
          <a href="https://github.com/Coordinated-Autonomous-Systems-Lab/roverdevkit" target="_blank" rel="noopener noreferrer">
            <span className="rd">RoverDevKit · faixas de roda, massa, entre-eixos e torque, com rovers reais</span>
            <span className="rk">↗ github</span>
          </a>
        </div>
        <ul>
          <li>
            Carrier, <i>Lunar Soil Simulation and Trafficability Parameters</i>,
            LPI/USRA: os cinco solos do projeto do LRV.
          </li>
          <li>
            Meirion-Griffith e Spenko: erro da conta de Bekker em roda pequena.
            Li só os resumos.
          </li>
          <li>
            <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2570191" target="_blank" rel="noopener noreferrer">
              Marino et al., 2008
            </a>
            : hipercubo latino com PRCC.
          </li>
        </ul>
      </section>
    </div>
  );
}
