import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

/**
 * Sprint de 16–22/dez/2026 · O rover na Lua.
 *
 * Escrita em 23/dez, depois de feita: é registro, não plano. Junta as duas
 * rodadas da semana, a física antes do rover (21/dez) e o rover sobre solo
 * deformável (22/dez).
 *
 * Reutiliza src/css/roadmap.css (escopo `.roadmap`).
 */
export default function RoadmapRoverLunar() {
  const luaHref = useBaseUrl('/docs/multicorpo/lua');
  const pragyanHref = useBaseUrl('/docs/multicorpo/pragyan');
  const anteriorHref = useBaseUrl('/docs/roadmaps/semana-2026-12-09');

  return (
    <div className="roadmap">
      <header className="rm-hero">
        <div className="countdown">
          <span className="big">1</span>
          <span className="sep mono">·······</span>
          <span className="goal">Um rover lunar andando em solo que afunda</span>
        </div>
        <span className="eyebrow">Semana · 16 dez → 22 dez</span>
        <h1>Do carro ao rover, na Lua</h1>
        <p className="lede">
          O <a href={anteriorHref}>buggy</a> fechou a parte do carro. Nesta
          semana eu fui para o alvo de verdade do projeto: um{' '}
          <b>rover lunar</b>, com a suspensão certa e um <b>solo</b> que
          responde como solo.
        </p>
      </header>

      <div className="callout amber">
        <span className="lbl">O registro honesto</span>
        Esta sprint foi escrita em <b>23/dez</b>, depois de feita. É um registro
        do que saiu, não um plano que eu segui. O trabalho ficou concentrado em
        dois dias, 21 e 22.
      </div>

      <section className="rm-sec">
        <div className="sec-head">
          <h2>A semana</h2>
        </div>
        <p className="sec-sub">
          Primeiro a física que vale para qualquer rover, depois o rover, por
          último o chão embaixo dele.
        </p>
        <div className="spine">
          <div className="stop seam">
            <div className="code">Segunda · 21 dez</div>
            <h3>A física antes do rover</h3>
            <ol className="steps">
              <li>Deixar a gravidade configurável no banco e nos nós do Godot, com 1,62 m/s² para a Lua.</li>
              <li>Trocar o motor infinito por um motor DC, com torque que cai com a velocidade.</li>
              <li>Medir a patinação média das rodas.</li>
              <li>Conferir o banco contra uma conta de papel do degrau. Com atrito baixo, bate a 1 cm (corrigido em 29/12: com quina viva, bate a 1,5 cm em todos os atritos).</li>
            </ol>
            <span className="doit">
              Publicado em <a href={luaHref}>O carro na Lua</a>
            </span>
          </div>
          <div className="stop">
            <div className="code">Terça · 22 dez</div>
            <h3>Montar o Pragyan</h3>
            <ol className="steps">
              <li>Escolher o rover: o <b>Pragyan</b>, da Chandrayaan-3, com medidas publicadas e modelo 3D aberto.</li>
              <li>Separar o modelo em peças no Blender e levar às medidas publicadas.</li>
              <li>Montar 12 corpos e 13 juntas no Jolt, com a <b>barra diferencial</b> que faltava desde o bogie.</li>
            </ol>
            <span className="doit">Parado, inclina 0,04° com a barra e 13,9° sem ela</span>
          </div>
          <div className="stop">
            <div className="code">Terça · 22 dez</div>
            <h3>Fazer o solo lunar</h3>
            <ol className="steps">
              <li>Escrever um solo em células de 1 cm, com Bekker para a pressão e Janosi para a tração.</li>
              <li>Guardar o sulco no chão, para a roda de trás andar em solo já compactado.</li>
              <li>Comparar com a integral das fórmulas: a carga bate em 0,5 %, e a tração fica de 5 a 23 % abaixo.</li>
              <li>Montar a cena para dirigir, com crateras, pedras e rampa.</li>
            </ol>
            <span className="doit">O rover deixa rastro e atola quando tem que atolar</span>
          </div>
          <div className="stop final">
            <div className="code">Terça · 22 dez</div>
            <h3>Medir e gravar</h3>
            <ol className="steps">
              <li>Achar a maior rampa na Lua e na Terra, chegando embalado e arrancando parado.</li>
              <li>Achar o maior degrau rígido: 8 cm na Lua, com roda de 8,5 cm de raio (corrigido em 28/12 para 5 cm, com quina viva).</li>
              <li>Gravar quatro vídeos: relevo, pedras e duas rampas.</li>
            </ol>
            <span className="doit">
              Publicado em <a href={pragyanHref}>Um rover num chão que afunda</a>
            </span>
          </div>
        </div>
      </section>

      <section className="rm-sec">
        <div className="sec-head">
          <h2>O que saiu desta sprint</h2>
        </div>
        <div className="deliver">
          <h3>Pronto até terça, 22 de dezembro</h3>
          <ul>
            <li>
              <b>O nó JoltRover</b>, que roda no Godot e no banco com o mesmo
              código.
            </li>
            <li>
              <b>O solo deformável</b>, separado da montagem. Dá para trocar por
              outro modelo sem mexer no rover.
            </li>
            <li>
              <b>O número principal:</b> na Lua, 22° de rampa chegando embalado e
              17° arrancando parado.
            </li>
          </ul>
        </div>
      </section>

      <section className="rm-sec">
        <div className="sec-head">
          <h2>Perguntas para o professor</h2>
        </div>
        <div className="qbox">
          <h3>O que eu não consigo decidir sozinho</h3>
          <ul>
            <li>O Pragyan serve como rover de referência do projeto?</li>
            <li>
              O <b>modelo de solo do Roberto e do Maurício</b> está em que
              formato? Comparo com o meu ou troco?
            </li>
            <li>Onde acho o torque de motor de um rover real? O que uso hoje é estimativa.</li>
          </ul>
        </div>
      </section>

      <section className="rm-sec">
        <div className="sec-head">
          <h2>O que ficou para depois</h2>
        </div>
        <div className="deliv">
          <div className="drow">
            <span className="dn">roda sozinha</span>
            <span className="dt">
              Testar uma roda só contra o degrau, para saber por que o banco sobe
              mais que a conta quando o atrito é alto.
            </span>
          </div>
          <div className="drow">
            <span className="dn">solo</span>
            <span className="dt">
              Garras da roda, solo empurrado para os lados e afundar mais ao
              patinar ainda não existem no modelo.
            </span>
          </div>
          <div className="drow">
            <span className="dn">fontes</span>
            <span className="dt">
              Achar a fonte primária do raio da roda e descobrir quem modelou a
              malha original do rover.
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}
