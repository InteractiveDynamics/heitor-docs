import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

/**
 * Roadmap da semana 9–15/dez/2026 · O buggy, agora sem adiar.
 *
 * Retomada depois de quatro semanas sem commit (último em 10/nov). O
 * entregável-âncora continua o do roadmap de 9–16/nov: trocar a caixa por um
 * modelo 3D de veículo off-road, com a mesma montagem física por baixo. A
 * diferença é a regra de corte: se a escolha do modelo travar, sigo com um
 * provisório e marco a troca como pendência.
 *
 * Reutiliza src/css/roadmap.css (escopo `.roadmap`).
 */
export default function RoadmapBuggyRetomada() {
  const molaHref = useBaseUrl('/docs/multicorpo/roda-com-mola');
  const bogieHref = useBaseUrl('/docs/multicorpo/rocker-bogie');
  const anteriorHref = useBaseUrl('/docs/roadmaps/semana-2026-11-09');

  return (
    <div className="roadmap">
      {/* hero */}
      <header className="rm-hero">
        <div className="countdown">
          <span className="big">1</span>
          <span className="sep mono">·······</span>
          <span className="goal">UM BUGGY NO DEGRAU ATÉ A REUNIÃO DE TERÇA</span>
        </div>
        <span className="eyebrow">Semana · 9 dez → 15 dez</span>
        <h1>
          O buggy, <span className="accent">agora sem adiar</span>
        </h1>
        <p className="lede">
          O alvo é o mesmo do <a href={anteriorHref}>roadmap de 9–16/nov</a>:
          trocar a caixa por um <b>modelo 3D de veículo off-road</b>, de
          preferência um buggy, com a montagem do{' '}
          <a href={molaHref}>carro com mola</a> por baixo. O que muda é a regra:
          o modelo fica escolhido até <b>quinta</b>, nem que seja provisório.
        </p>
      </header>

      <div className="callout amber" style={{marginTop: 22}}>
        <span className="lbl">◈ o registro honesto</span>
        Meu último commit é de <b>10/nov</b>. O roadmap de 9–16/nov não saiu,
        nem o de 30/nov–8/dez que eu tinha anotado no segundo cérebro: não há
        modelo escolhido, nem buggy no Godot, nem medição. Foram quatro
        semanas paradas. O que já existe continua de pé: a roda entra 1,6 cm
        no degrau (corrigido em 29/12 para menos de 1 mm, com quina viva) e pula a 1,2 m/s, contra 20 cm e 12 m/s do raio.
      </div>

      {/* 01 · a regra de corte */}
      <section className="rm-sec">
        <div className="sec-head">
          <span className="num">★</span>
          <h2>A regra que faltou</h2>
        </div>
        <p className="sec-sub">
          Travei duas vezes no mesmo ponto: procurar o modelo perfeito. Por
          isso, desta vez, a escolha tem prazo e tem saída.
        </p>

        <div className="deliv">
          <div className="drow">
            <span className="dn mono">prazo</span>
            <span className="dt">
              Modelo fechado até <b>quinta, 10/dez</b>. Passou disso, sigo com o
              melhor candidato que tiver.
            </span>
          </div>
          <div className="drow">
            <span className="dn mono">provisório</span>
            <span className="dt">
              Se nenhum servir (licença, rodas soltas, escala), uso um
              provisório e marco a troca como <b>pendência</b> na entrada.
              Medir com um modelo imperfeito vale mais do que não medir.
            </span>
          </div>
          <div className="drow">
            <span className="dn mono">critério</span>
            <span className="dt">
              O mesmo de novembro: licença CC0 ou CC-BY, as quatro rodas como
              malhas separadas, escala real e glTF/GLB (ou conversível no
              Blender).
            </span>
          </div>
        </div>
      </section>

      {/* 02 · a semana */}
      <section className="rm-sec">
        <div className="sec-head">
          <span className="num">⇉</span>
          <h2>A semana</h2>
        </div>
        <p className="sec-sub">
          Primeiro escolher, depois vestir o carro, por último medir. A física
          não muda de lugar: o que muda são as medidas e a casca.
        </p>

        <div className="spine">
          <div className="stop seam">
            <div className="code">QUA–QUI · 9–10 DEZ</div>
            <h3>Escolher o modelo (com prazo)</h3>
            <ol className="steps">
              <li>
                Anotar no <code>estado.md</code> do segundo cérebro onde parei e
                o que ficou pendente, para não depender da memória.
              </li>
              <li>
                Levantar de 3 a 5 candidatos de buggy (jipe como reserva), com
                licença, autor, formato, polígonos e se as rodas são peças
                separadas.
              </li>
              <li>
                Abrir o finalista no Blender, conferir a escala, separar as
                rodas se precisar e exportar em glTF.
              </li>
              <li>
                Escrever a <b>nota de decisão</b>: qual modelo, por quê, e a
                atribuição dos créditos.
              </li>
            </ol>
            <span className="doit">↳ modelo escolhido até quinta</span>
          </div>
          <div className="stop">
            <div className="code">SEX · 11 DEZ</div>
            <h3>Vestir o carro com o buggy</h3>
            <ol className="steps">
              <li>
                Tirar do modelo o entre-eixos, a bitola, o raio e a largura da
                roda, e levar para o <code>CarParams</code>. Massa e mola de um
                buggy real, com fonte; se não achar, manter as atuais e dizer.
              </li>
              <li>
                Pendurar as malhas nos nós <code>Chassis</code> e{' '}
                <code>Wheel0..3</code> do <code>JoltCar</code>. O colisor do
                chassi continua uma caixa.
              </li>
              <li>
                Passar o <code>revisor-fisico</code> na montagem com as medidas
                novas, antes de medir.
              </li>
            </ol>
            <span className="doit">↳ o buggy andando no Jolt</span>
          </div>
          <div className="stop final">
            <div className="code">SÁB–SEG · 12–14 DEZ</div>
            <h3>Medir, gravar e publicar</h3>
            <ol className="steps">
              <li>
                Rodar o degrau com as medidas do buggy (<code>--testers</code>{' '}
                e varredura, 4 e 8 sub-passos, μ = 1 e 0,7) e comparar com o
                carro-caixa numa tabela.
              </li>
              <li>Gravar o buggy no degrau.</li>
              <li>
                Publicar a entrada com o vídeo e passar o{' '}
                <code>conferente-de-numeros</code> antes.
              </li>
              <li>
                Escrever 3 a 5 linhas de resumo para levar à reunião.
              </li>
            </ol>
            <span className="doit">↳ entrada publicada antes de terça</span>
          </div>
        </div>

        <div className="callout" style={{marginTop: 22}}>
          <span className="lbl">◈ pendência pequena, só se sobrar tempo</span>
          No degrau de 0,50 m, o "não sobe" do rocker e do bogie pode ser a{' '}
          <b>caixa do chassi batendo na face</b>, e não o mecanismo. Conferir
          no banco e, se for isso, pôr nota de correção na entrada do{' '}
          <a href={bogieHref}>bogie</a>. É a primeira coisa que corto.
        </div>
      </section>

      {/* 03 · perguntas */}
      <section className="rm-sec">
        <div className="sec-head">
          <span className="num">?</span>
          <h2>Perguntas para o professor</h2>
        </div>
        <div className="qbox">
          <h3>Ainda abertas desde novembro</h3>
          <ul>
            <li>
              O off-road tem que ser algum <b>específico</b>, como um Baja SAE
              de equipe com dados reais de massa e suspensão, ou um buggy com
              proporções plausíveis serve?
            </li>
            <li>
              O limite de subida depende do <b>atrito</b> (μ = 1 sobe 0,50 m,
              μ = 0,7 para em 0,30 m, corrigido em 29/12 para 0,26–0,28 m, com
              quina viva). Que valor eu uso? Isso já é ponte para o
              modelo de solo do Roberto e do Maurício: em que formato ele está,
              e com quem eu falo?
            </li>
            <li>
              O render no Blender é para os vídeos de divulgação, ou também
              precisa sair da simulação?
            </li>
          </ul>
        </div>
      </section>

      {/* 04 · trava de escopo */}
      <section className="rm-sec">
        <div className="sec-head">
          <span className="num">✕</span>
          <h2>Esta semana eu NÃO vou</h2>
        </div>
        <div className="rm-guard">
          <span className="lbl">✕ trava de escopo</span>
          <p className="sub">
            <b>Uma coisa só: o buggy no degrau.</b> Depois de quatro semanas
            paradas, escopo pequeno e fechado vale mais que plano grande.
          </p>
          <ul>
            <li>Procurar o modelo perfeito depois de quinta</li>
            <li>Colisor de chassi com a forma do buggy (fica caixa)</li>
            <li>Diferencial, modelo de pneu, solo ou terreno</li>
            <li>Pista com obstáculos, render no Blender e posts</li>
          </ul>
        </div>
      </section>

      {/* 05 · entregáveis */}
      <section className="rm-sec">
        <div className="sec-head">
          <span className="num">✔</span>
          <h2>O que sai desta sprint</h2>
        </div>
        <div className="deliver">
          <h3>Até segunda, 14 de dezembro (reunião na terça, 15)</h3>
          <ul>
            <li>
              <b>A nota de escolha</b> do modelo off-road, com licença e
              atribuição (ou o provisório, com a troca marcada).
            </li>
            <li>
              <b>O buggy no Godot</b>, com a física do carro com mola e as
              medidas do modelo.
            </li>
            <li>
              <b>A tabela</b> buggy × carro-caixa no degrau, o vídeo e a
              entrada publicada.
            </li>
          </ul>
        </div>
        <p style={{marginTop: 18}}>
          A montagem física que vai por baixo está em{' '}
          <a href={molaHref}>A roda de verdade, com mola</a>.
        </p>
      </section>
    </div>
  );
}
