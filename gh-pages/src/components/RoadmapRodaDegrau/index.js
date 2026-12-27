import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

// As tabelas largas mantêm as unidades e o foco ao rolar no celular.
function Tabela({titulo, colunas, linhas}) {
  return (
    <div role="region" aria-label={titulo} tabIndex={0} style={{overflowX: 'auto', marginBlock: '1.25rem'}}>
      <table style={{margin: 0, fontVariantNumeric: 'tabular-nums'}}>
        <caption className="so-leitor">{titulo}</caption>
        <thead>
          <tr>{colunas.map((nome) => <th scope="col" key={nome}>{nome}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map(([nome, ...dados]) => (
            <tr key={nome}>
              <th scope="row" style={{verticalAlign: 'middle'}}>{nome}</th>
              {dados.map((dado, i) => <td key={colunas[i + 1]}>{dado.replaceAll(' %', '\u00a0%')}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function RoadmapRodaDegrau() {
  const anterior = useBaseUrl('/docs/roadmaps/semana-2026-12-16');
  const pragyan = useBaseUrl('/docs/multicorpo/pragyan');
  return (
    <div className="roadmap">
      <header className="rm-hero">
        <div className="countdown">
          <span className="big">Rascunho</span>
          <span className="goal">Reunião de terça · 29 dez 2026</span>
        </div>
        <span className="eyebrow">Semana · 23 dez → 29 dez</span>
        <h1>Uma roda na quina</h1>
        <p className="lede">
          Na <a href={anterior}>semana passada</a>, o carro passou de um degrau
          mais alto do que a conta previa. O que acontece quando tiro o outro
          eixo e deixo só a roda e o motor?
        </p>
      </header>

      <div className="callout amber">
        <span className="lbl">Veredito</span>
        <b>Não encontrei evidência de atrito extra na quina.</b> A roda de 85 mm
        passou um pouco da previsão. Ao reduzir a velocidade, a diferença
        diminuiu. O excesso de impulso tangencial ficou dentro do ruído
        dos controles. Ainda falta
        medir quanto o outro eixo ajuda o carro.
      </div>

      <section className="rm-sec">
        <div className="sec-head"><h2>O limite de partida</h2></div>
        <p>
          A roda começa em repouso, tangente à quina, no instante em que o
          piso de baixo deixa de sustentá-la. O motor gira a roda sem empurrar
          o centro. Para equilibrar o peso, a reação da quina precisa ser
          vertical. Quanto mais alto o degrau, mais atrito isso exige.
        </p>
        <p>
          Com raio <b>r</b> e atrito <b>μ</b>, a altura limite é{' '}
          <b>h* = r (1 − 1/√(1 + μ²))</b>. A conta despreza acelerações.
          No carro, a força horizontal transmitida pelo outro eixo muda o equilíbrio.
        </p>
        <p>
          Para a roda de 85 mm, a tabela mostra o erro relativo a h* em duas
          alturas vizinhas, a maior que subiu e a primeira que falhou.
          A largura do intervalo mede a resolução da busca.
        </p>
        <Tabela
          titulo="Erro de altura para raio de 85 mm, quina viva e velocidade de 0,05 m/s"
          colunas={['μ', 'h* (mm)', 'Cilindro (%)', 'Esfera (%)']}
          linhas={[
            ['0,3', '3,58', '3,74–5,40', '3,74–5,40'],
            ['0,4', '6,08', '2,46–3,44', '3,44–4,42'],
            ['0,6', '12,11', '1,97–2,52', '1,97–2,52'],
            ['0,8', '18,63', '1,61–1,97', '1,61–1,97'],
            ['1', '24,90', '1,09–1,36', '1,36–1,63'],
            ['1,2', '30,58', '0,96–1,18', '1,18–1,40'],
          ]}
        />
        <p>
          Com μ = 1, o erro da esfera caiu de 1,36–1,63 % para 0,56–0,83 %
          quando reduzi a velocidade de 0,05 para 0,025 m/s. O refinamento
          conjunto deu o mesmo intervalo na esfera. No cilindro, o motor
          saturou e houve penetração excessiva nessa série refinada.
        </p>
        <p>
          Para testar o atrito, descontei a gravidade da variação da quantidade
          de movimento. Nas pontas válidas, o maior excesso tangencial na normal
          registrada foi menor que o resíduo do controle sem atrito. O teste cobre
          os primeiros oito subpassos e a resultante dos contatos.
        </p>
        <p className="sec-sub">
          Em <code>limites.csv</code>, use as séries <code>base</code>,{' '}
          <code>lento</code> e <code>fino</code>, forma, raio e μ.
          Em <code>contatos.csv</code>, cruze caso e id com as fases L, U e
          controle de <code>tentativas.csv</code>.
        </p>
      </section>

      <section className="rm-sec">
        <div className="sec-head"><h2>Duas maneiras de subir a rampa</h2></div>
        <p>
          O <a href={pragyan}>Pragyan</a> parte freado na encosta com alvo
          de 0,10 m/s ou chega pelo plano com alvo de 0,20 m/s. Na chegada,
          as duas traseiras precisam ter saído da curva de transição antes
          dos últimos dez segundos.
        </p>
        <Tabela
          titulo="Rampa do Pragyan com 8 e 16 subpassos"
          colunas={['Gravidade', 'Partida na encosta', 'Chegada pelo plano']}
          linhas={[
            ['Lua', '17° sobe, 18° falha', '22° sobe, 23° sem tempo'],
            ['Terra', '13° sobe, 14° falha', '21° sobe, 22° sem tempo'],
          ]}
        />
        <p>
          <b>Na chegada, só temos um limite inferior.</b> No grau seguinte e em
          todos os mais íngremes, alguma traseira ainda estava na entrada da rampa
          no início da medição. Isso deixa em aberto até onde o rover subiria com mais tempo.
        </p>
        <p>
          Exigi avanço nas duas metades da janela e mais de 10 mm no total.
          A cada grau, de 0° a 30°, o rover recebeu solo novo com células
          de 10 mm. A entrada também muda a geometria, o tempo de carga e
          o sulco que as rodas encontram.
        </p>
        <p className="sec-sub">
          Em <code>rampas.csv</code>, filtre por modo, gravidade, subpassos e grau.
          Os limites se repetiram com 8 e 16 subpassos e cortes de 5, 10 e 20 mm.
          Com 8 subpassos, na maior inclinação aprovada, o centro entrou a 0,164 m/s
          na Lua e 0,173 m/s na Terra.
        </p>
      </section>

      <section className="rm-sec">
        <div className="sec-head"><h2>O solo contra a integral</h2></div>
        <p>
          Prendi a roda a uma trajetória conhecida e comparei a soma das forças
          nas células com a integral de Bekker e Janosi no arco de contato.
          A carga vertical e a tração líquida respondem de maneiras diferentes
          ao tamanho da célula.
        </p>
        <Tabela
          titulo="Diferença percentual entre grade e integral"
          colunas={['Erro em relação à integral', 'Célula de 10 mm', 'Célula de 5 mm']}
          linhas={[
            ['Carga, maior erro absoluto', '0,46 %', '0,21 %'],
            ['Tração a 20 % de patinação', '−23,05 a −12,95 %', '−9,52 a −6,20 %'],
            ['Tração a 60 % de patinação', '−9,64 a −5,00 %', '−4,30 a −2,30 %'],
          ]}
        />
        <p>
          A malha fina reduziu a diferença absoluta de carga, tração e torque em
          cada par. <b>A tração ainda troca de sinal</b> a 16 mm de afundamento e
          5 % de patinação. A integral dá +0,146 N. As grades de 10 e 5 mm dão
          −0,271 e −0,164 N, diferenças de −0,417 e −0,310 N.
        </p>
        <p className="sec-sub">
          Em <code>solo.csv</code>, os pares combinam 4, 8 e 16 mm com 5, 20 e
          60 % de patinação em cada malha. Dois espaçamentos ainda são poucos
          para medir a ordem de convergência.
        </p>
      </section>

      <section className="rm-sec">
        <div className="sec-head"><h2>Como repetir</h2></div>
        <p>
          Na raiz do repositório, os arquivos em <code>gdjolt/results/roda-degrau</code>{' '}
          trazem o comando de cada linha na coluna <code>command</code>.
          Os parâmetros e as ressalvas estão em <code>execucao.md</code>.
        </p>
        <details>
          <summary>Comandos do banco de ensaio</summary>
          <p><code>gdjolt/build/tools/wheel_probe --sweep --out=gdjolt/build/repeticao</code></p>
          <p><code>gdjolt/build/tools/rover_probe rampa --gravity=1.62 --speed=0.1 --substeps=8 --cell=0.01 --faixa=0,30,1 --csv</code></p>
          <p><code>gdjolt/build/tools/rover_probe chegada --gravity=1.62 --speed=0.2 --substeps=8 --cell=0.01 --faixa=0,30,1 --csv</code></p>
          <p>Repetir os dois protocolos com 16 subpassos e ambos os pares na Terra, com <code>--gravity=9.81</code>.</p>
          <p><code>gdjolt/build/tools/rover_probe celula --cell=0.01 --csv</code></p>
          <p><code>gdjolt/build/tools/rover_probe celula --cell=0.005 --csv</code></p>
        </details>
      </section>

      <section className="rm-sec">
        <div className="sec-head"><h2>Perguntas para o professor</h2></div>
        <p>
          No rover simulado, o raio da roda, a geometria da barra diferencial
          e o torque ainda dependem de estimativas. Os ângulos medidos valem
          para esse modelo e essas velocidades.
        </p>
        <div className="qbox">
          <ul>
            <li>O Pragyan serve como referência para o projeto?</li>
            <li>Em que formato está o modelo de solo do Roberto e do Maurício?
              Faz mais sentido compará-lo com o atual ou substituir o atual?</li>
            <li>Onde encontrar uma fonte primária para o torque do motor de um rover real?</li>
          </ul>
        </div>
      </section>
    </div>
  );
}
