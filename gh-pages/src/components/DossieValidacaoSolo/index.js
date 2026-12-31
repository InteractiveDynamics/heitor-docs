import React from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

import R from './resumo.json';

/**
 * Doc técnica · Dinâmica multicorpo · Sessão de 31/dez/2026.
 * Décima quarta entrada: o solo do gdjolt contra três ensaios de roda única.
 *
 * Os números e os gráficos saem de resumo.json, que
 * gdjolt/tools/validacao_solo/refazer.py escreve. Não editar esse arquivo à mão.
 */

const n = (v, casas = 0) =>
  Number(v.toFixed(casas)).toString().replace('.', ',').replace('-', '−');
const sinal = (v, casas = 0) => {
  const t = n(v, casas);
  return Number(v.toFixed(casas)) > 0 ? `+${t}` : t;
};

const erro = (fonte, grandeza, variante = 'principal') =>
  R.erros.find((l) => l.fonte === fonte && l.grandeza === grandeza && l.variante === variante);
const pct = (...a) => n(erro(...a).erro_pct_mediano);
const FONTES = ['andy2', 'yoshida', 'mer'];
const NOME = {andy2: 'Inotsume, 2015', yoshida: 'Yoshida et al., 2003', mer: 'Zhou et al., 2014 (MER)'};

// Uma cor por carga: a maior em azul, a menor em ocre. Conferidas para daltonismo.
const AZUL = '#5a9bd8';
const OCRE = '#c08a2c';
const cor = (fonte, carga) => (carga === Math.max(...R.fontes[fonte].cargas) ? AZUL : OCRE);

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

const W = 320;
const H = 250;
const M = {e: 34, d: 12, c: 12, b: 42};

/** Eixos, linhas e pontos com barra. `linhas`: {pts: [[x, y]], cor, tracejada}. */
function Grafico({titulo, x, y, linhas, pontos = []}) {
  const px = (v) => M.e + ((v - x.de) / (x.ate - x.de)) * (W - M.e - M.d);
  const py = (v) => H - M.b - ((v - y.de) / (y.ate - y.de)) * (H - M.b - M.c);
  const marcas = (e) => Array.from({length: Math.round((e.ate - e.de) / e.passo) + 1}, (_, i) => e.de + i * e.passo);
  const letra = {fill: 'var(--ink-mid)', fontSize: 13, fontFamily: 'var(--font-body)'};
  return (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={titulo} style={{display: 'block', width: '100%', height: 'auto'}}>
      {marcas(y).map((v) => (
        <g key={v}>
          <line x1={M.e} x2={W - M.d} y1={py(v)} y2={py(v)} stroke={Math.abs(v) < 1e-9 ? 'var(--line)' : 'var(--line-soft)'} />
          <text x={M.e - 7} y={py(v) + 4} textAnchor="end" {...letra}>
            {n(v, 2)}
          </text>
        </g>
      ))}
      {marcas(x).map((v) => (
        <text key={v} x={px(v)} y={H - M.b + 18} textAnchor="middle" {...letra}>
          {n(v * (x.escala || 1), 2)}
        </text>
      ))}
      <text x={(M.e + W - M.d) / 2} y={H - 5} textAnchor="middle" {...letra}>
        {x.nome}
      </text>
      {linhas.map((l, i) => (
        <polyline
          key={i}
          points={l.pts.map(([a, b]) => `${px(a).toFixed(1)},${py(b).toFixed(1)}`).join(' ')}
          fill="none"
          stroke={l.cor}
          strokeWidth="2"
          strokeLinejoin="round"
          strokeDasharray={l.tracejada}
        />
      ))}
      {pontos.map((p, i) => (
        <g key={i}>
          <title>{p.texto}</title>
          {p.barra > 0 && <line x1={px(p.x)} x2={px(p.x)} y1={py(p.y - p.barra)} y2={py(p.y + p.barra)} stroke={p.cor} strokeWidth="1.5" />}
          <circle cx={px(p.x)} cy={py(p.y)} r="4.5" fill={p.cor} stroke="var(--bg)" strokeWidth="2" />
          <circle cx={px(p.x)} cy={py(p.y)} r="12" fill="transparent" />
        </g>
      ))}
    </svg>
  );
}

function Legenda({itens}) {
  return (
    <div style={{display: 'flex', flexWrap: 'wrap', gap: '4px 18px', fontSize: '0.86rem', color: 'var(--ink-mid)', margin: '6px 0'}}>
      {itens.map((i) => (
        <span key={i.nome} style={{display: 'inline-flex', alignItems: 'center', gap: 7}}>
          <svg width="26" height="12" aria-hidden="true">
            {i.ponto ? (
              <circle cx="13" cy="6" r="4.5" fill={i.cor} />
            ) : (
              <line x1="0" x2="26" y1="6" y2="6" stroke={i.cor} strokeWidth="2" strokeDasharray={i.tracejada} />
            )}
          </svg>
          {i.nome}
        </span>
      ))}
    </div>
  );
}

const grade = {display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 290px), 1fr))', gap: '18px 28px'};

const EIXO_Y = {
  andy2: {tracao: {de: -10, ate: 50, passo: 10}, afundamento: {de: 0, ate: 50, passo: 10}},
  yoshida: {tracao: {de: -5, ate: 20, passo: 5}, afundamento: {de: 0, ate: 40, passo: 10}},
  mer: {tracao: {de: -20, ate: 100, passo: 20}, afundamento: {de: 0, ate: 40, passo: 10}},
};
const OUTRA = {yoshida: ['fig4', 'modelo, rigidez da Fig. 4'], mer: ['K_do_autor', 'modelo, K ajustado pelos autores']};
const GRANDEZA = {tracao: ['Tração', 'N'], afundamento: ['Afundamento', 'mm']};

function Ensaio({fonte}) {
  const f = R.fontes[fonte];
  const outra = OUTRA[fonte];
  const curva = (variante, carga, g) =>
    R.curvas.filter((c) => c.fonte === fonte && c.variante === variante && c.carga_N === carga).map((c) => [c.patinacao, c[g]]);
  const semCarga = R.ensaios.some((e) => e.fonte === fonte && e.carga_N === null);
  return (
    <figure className="shot">
      <Legenda
        itens={[
          ...f.cargas.map((c) => ({nome: `ensaio, ${n(c, 1)} N`, cor: cor(fonte, c), ponto: true})),
          ...(semCarga ? [{nome: 'ensaio, carga não informada', cor: 'var(--ink-mid)', ponto: true}] : []),
          ...f.cargas.map((c) => ({nome: `modelo, ${n(c, 1)} N`, cor: cor(fonte, c)})),
          ...(outra ? [{nome: outra[1], cor: 'var(--ink-mid)', tracejada: '5 4'}] : []),
        ]}
      />
      <div style={grade}>
        {['tracao', 'afundamento'].map((g) => (
          <div key={g}>
            <div style={{color: 'var(--ink)', fontWeight: 600, fontSize: '0.92rem'}}>
              {GRANDEZA[g][0]} ({GRANDEZA[g][1]})
            </div>
            <Grafico
              titulo={`${GRANDEZA[g][0]} por patinação, ${NOME[fonte]}: ensaio e modelo. Os valores estão na tabela de pontos.`}
              x={{de: 0, ate: fonte === 'mer' ? 0.7 : 1, passo: fonte === 'mer' ? 0.1 : 0.2, escala: 100, nome: 'patinação (%)'}}
              y={EIXO_Y[fonte][g]}
              linhas={f.cargas.flatMap((c) => [
                {pts: curva('principal', c, g), cor: cor(fonte, c)},
                ...(outra ? [{pts: curva(outra[0], c, g), cor: cor(fonte, c), tracejada: '5 4'}] : []),
              ])}
              pontos={R.ensaios
                .filter((e) => e.fonte === fonte && e.grandeza === g)
                .map((e) => ({
                  x: e.patinacao,
                  y: e.valor,
                  barra: (e.desvio || 0) + e.leitura,
                  cor: e.carga_N ? cor(fonte, e.carga_N) : 'var(--ink-mid)',
                  texto: `patinação ${n(100 * e.patinacao)} %: ${n(e.valor, 1)} ${GRANDEZA[g][1]}${e.desvio ? ` ± ${n(e.desvio, 1)}` : ''}`,
                }))}
            />
          </div>
        ))}
      </div>
      <figcaption>
        {f.referencia} Solo: {f.solo_nome}. Roda de {n(1000 * f.raio)} × {n(1000 * f.largura)} mm (raio × largura). Barra: desvio do ensaio mais erro de leitura.
      </figcaption>
    </figure>
  );
}

const linhaErro = (fonte, variante, nome) => {
  const t = erro(fonte, 'tracao', variante);
  const z = erro(fonte, 'afundamento', variante);
  return [
    nome,
    `${n(t.erro_pct_mediano)} % (${sinal(t.erro_pct_min)} a ${sinal(t.erro_pct_max)})`,
    `${n(100 * t.erro_sobre_carga)} %`,
    `${t.dentro_da_incerteza} de ${t.pontos}`,
    `${n(z.erro_pct_mediano)} % (${sinal(z.erro_pct_min)} a ${sinal(z.erro_pct_max)})`,
    variante === 'principal' ? `${t.veredito} / ${z.veredito}` : 'só contexto',
  ];
};

const ajuste = (prova, modelo, de, em = de) =>
  R.ajuste.find((l) => l.prova === prova && l.modelo === modelo && l.ajustado_em === de && l.testado_em === em);
const ez = (l) => (l.erro_afunda_pct === '' ? '—' : `${n(l.erro_afunda_pct)} %`);
const par = (l) => `${n(l.erro_tracao_pct_carga, 1)} % / ${ez(l)}`;
const FAIXA = {0: 'até 20 %', 0.2: '20 a 50 %', 0.5: '50 % ou mais'};
const faixa = (fonte, g, de) => {
  const l = R.faixas.find((k) => k.fonte === fonte && k.grandeza === g && k.de === de);
  // Yoshida não informa a carga do afundamento: fica fora, como na régua.
  return l && !(fonte === 'yoshida' && g === 'afundamento') ? `${sinal(l.erro_pct)} %` : '—';
};
const conf = (fonte, s) => R.conferencia.linhas.find((l) => l.fonte === fonte && l.patinacao === s);
const SOLO = {atual: 'como está', amolecido: 'rigidez cai com a patinação', sem_numericos: 'sem retorno elástico nem amortecimento'};
const alav = (solo, parametro) =>
  R.alavancas
    .filter((l) => l.solo === solo && l.parametro === parametro)
    .map((l) => sinal(100 * l.ganho))
    .join(' / ');
const difMax = (a, b) => Math.max(...R.conferencia.linhas.map((l) => Math.abs(l[a] - l[b])));
const EXCESSO = R.amortecimento.map((l) => l.excesso_pct);
const AUTOR = R.conferencia.autor.menor_lado;
const PIOR_AFUNDA = Math.min(...R.faixas.filter((l) => l.grandeza === 'afundamento').map((l) => l.razao_min));
const raio = (solo) =>
  R.raio
    .filter((l) => l.solo === solo && l.patinacao === 0.65)
    .sort((a, b) => a.raio_m - b.raio_m)
    .map((l) => [l.raio_m, 100 * l.tracao_sobre_carga]);

const DESCARTADOS = [
  ['Ding et al., 2011', 'só o resumo abriu'],
  ['Wang e Han, 2016', 'o PDF não abriu'],
  ['Hurrell et al., 2025 (Rashid-1, 24,5 N)', 'não abriu; é o mais parecido com o nosso rover, e o primeiro a buscar'],
  ['Leite et al., DLR', 'o texto não dá raio, largura nem K'],
  ['Abubakar et al., 2023', 'medidas da roda e do solo não parecem confiáveis'],
  ['Yoshida e Ishigami, 2004', 'só publica força lateral'],
  ['Irani et al.', 'a rigidez do solo foi ajustada na própria roda'],
];

export default function DossieValidacaoSolo() {
  const exploradorHref = useBaseUrl('/docs/multicorpo/explorador-rover');
  const A = R.alcance;

  return (
    <div className="dossie tecnica mcorpo">
      <header className="hero-block">
        <div className="eyebrow">Multicorpo de verdade · validação do solo</div>
        <h1>O nosso solo bate com ensaios?</h1>
        <p className="lede">
          O rover do <code>gdjolt</code> anda num solo de Bekker com Janosi que
          eu só tinha conferido contra a própria conta. Agora comparei com{' '}
          <b>três ensaios publicados de roda única</b>, com os parâmetros de cada
          artigo e sem ajustar nada.
        </p>
        <div className="telemetry-strip">
          <span>sessão · 31 dez</span>
          <span>
            ensaios · <b>3 fontes, 5 curvas de carga</b>
          </span>
          <span>
            código · <b>tools/validacao_solo</b>
          </span>
        </div>
      </header>

      <div className="callout">
        <b>Quanto confiar, em uma frase:</b> não uso este solo para prever um
        número, porque a tração errou {pct('andy2', 'tracao')} %,{' '}
        {pct('yoshida', 'tracao')} % e {pct('mer', 'tracao')} % (mediana de cada
        ensaio) e o afundamento medido chegou a {n(1 / PIOR_AFUNDA)} vezes o
        calculado; uso só para comparar projetos dentro do mesmo solo.
      </div>

      <div className="callout">
        <b>Na Lua é extrapolação.</b> Os ensaios vão de 24,5 a 135 N por roda, na
        gravidade da Terra. Os {A.projetos} projetos do explorador têm de{' '}
        {n(A.lua_min, 1)} a {n(A.lua_max, 1)} N por roda na Lua. Nenhum está
        dentro da faixa ensaiada.
      </div>
      <div className="hero-meta">
        <span>
          a entrada anterior · <a href={exploradorHref}>Que rover sobe mais?</a>
        </span>
      </div>

      <section>
        <div className="sec-head">
          <span className="sec-num">01</span>
          <h2>Os três ensaios</h2>
        </div>
        <p className="sec-intro">
          Só entrou artigo que eu abri inteiro e que traz carga, roda, solo e
          tração por patinação.
        </p>
        <Tabela
          cab={['Fonte', 'Solo', 'Roda (raio × largura)', 'Carga', 'Garras', 'Onde está']}
          linhas={FONTES.map((k) => {
            const f = R.fontes[k];
            return [NOME[k], f.solo_nome, `${n(1000 * f.raio)} × ${n(1000 * f.largura)} mm`, `${f.cargas.map((c) => n(c, 1)).join(' e ')} N`, f.garras, f.onde];
          })}
          texto={[1, 4, 5]}
        />
        <p>
          Os valores saem das figuras. Em Inotsume e Yoshida a figura é vetorial,
          e li as coordenadas do próprio desenho. Em Zhou ela é imagem: o erro de
          leitura é de 0,16 N e 0,13 mm. Conferi as três desenhando os pontos
          lidos por cima da figura.
        </p>
        <ul>
          <li>
            <b>Yoshida tem dois solos possíveis.</b> A rigidez impressa na tabela
            não reproduz a Fig. 4 do mesmo artigo. A principal é a tabela; a outra
            sai dos pontos de placa da Fig. 4.
          </li>
          <li>
            <b>Zhou mediu K = 0,6 mm</b> no cisalhamento e depois ajustou para
            14,6 mm nesta mesma roda. A principal é o valor medido.
          </li>
          <li>
            <b>As três rodas têm garra; o modelo principal é liso</b>, como no
            explorador.
          </li>
        </ul>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">02</span>
          <h2>Modelo contra ensaio</h2>
        </div>
        <p className="sec-intro">
          Pontos são o ensaio, linhas são o <code>rover_probe</code>. A régua foi
          fixada antes de rodar: erro mediano de até 30 % serve para número; de
          30 a 60 %, para comparar projetos; acima disso, ou com o sinal trocado
          em mais de um quarto dos pontos, não serve.
        </p>
        {FONTES.map((k) => (
          <React.Fragment key={k}>
            <h3>{NOME[k]}</h3>
            <Ensaio fonte={k} />
          </React.Fragment>
        ))}
        <h3>Erro por ensaio</h3>
        <Tabela
          cab={['Ensaio', 'Erro da tração: mediana (faixa)', 'Erro da tração / carga', 'Pontos dentro da incerteza', 'Erro do afundamento', 'Régua: tração / afundamento']}
          linhas={[
            linhaErro('andy2', 'principal', 'Inotsume'),
            linhaErro('andy2', 'garra_teto', 'Inotsume, garra no teto'),
            linhaErro('yoshida', 'principal', 'Yoshida, tabela'),
            linhaErro('yoshida', 'fig4', 'Yoshida, Fig. 4'),
            linhaErro('yoshida', 'garra_teto', 'Yoshida, garra no teto'),
            linhaErro('mer', 'principal', 'Zhou, K medido'),
            linhaErro('mer', 'K_do_autor', 'Zhou, K dos autores'),
            linhaErro('mer', 'garra_real_arco', 'Zhou, 31 garras de 6 mm'),
          ]}
          texto={[5]}
        />
        <p>
          O afundamento de Yoshida fica fora da régua: a figura não diz a carga, e
          comparei com as duas. “Garra no teto” é a correção empírica <code>arco</code>{' '}
          no limite dela, 1,6 vez a tensão de corte. O acerto de Yoshida com ela
          não vale como validação: não sei quantas garras a roda tinha.
        </p>
        <details>
          <summary>Todos os pontos lidos</summary>
          <Tabela
            cab={['Ensaio', 'Grandeza', 'Carga', 'Patinação', 'Valor lido', 'Desvio do ensaio', 'Erro de leitura', 'Figura']}
            linhas={R.ensaios.map((e) => [
              NOME[e.fonte],
              e.grandeza === 'torque' ? 'torque (N·m)' : `${GRANDEZA[e.grandeza][0].toLowerCase()} (${GRANDEZA[e.grandeza][1]})`,
              e.carga_N ? `${n(e.carga_N, 1)} N` : 'não informada',
              `${n(100 * e.patinacao, 1)} %`,
              n(e.valor, 2),
              e.desvio ? n(e.desvio, 2) : '—',
              n(e.leitura, 2),
              e.figura,
            ])}
          />
        </details>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">03</span>
          <h2>De onde vem o erro</h2>
        </div>
        <ul>
          <li>
            <b>O modelo não afunda mais quando patina.</b> No ensaio do Inotsume o
            afundamento sobe de 8 para 44 mm entre 5 e 80 % de patinação. No nosso
            solo ele fica em 7 mm.
          </li>
          <li>
            <b>O K medido por Zhou não serve para a roda.</b> Com 0,6 mm, a tração
            satura logo no começo e fica em torno do dobro da medida, ou mais. Os próprios autores
            dizem que os valores iniciais reproduziram mal a tendência.
          </li>
          <li>
            <b>O retorno elástico empurra a roda.</b> A constante{' '}
            <code>elastic</code> do código não tem medida por trás, e sustenta a
            parte de trás do contato. No caso do Inotsume, com 20 % de patinação,
            a tração é {n(conf('andy2', 0.2).tracao_banco, 1)} N com ela e{' '}
            {n(conf('andy2', 0.2).tracao_sem_elastico, 1)} N sem ela. O ensaio deu
            17,5 N: parte do acerto vem daí.
          </li>
          <li>
            <b>O amortecimento de corte infla a tração na Lua.</b> A constante{' '}
            <code>damp_shear</code> também é só numérica e cresce com a
            velocidade. Nos ensaios rodei devagar, e ela quase some. Na velocidade
            do explorador, com carga lunar, a tração sai de{' '}
            {n(Math.min(...EXCESSO))} a {n(Math.max(...EXCESSO))} % maior que com a
            roda dez vezes mais lenta. O efeito é maior com menos carga.
          </li>
        </ul>
        <h3>Não é erro de conta</h3>
        <p>
          De 10 a 80 % de patinação, o banco bate com a integral da roda em até{' '}
          {n(difMax('tracao_banco', 'tracao_conta'), 1)} N de tração. Com célula de
          2,5 mm em vez de 5 mm, a mudança é de até{' '}
          {n(difMax('tracao_banco', 'tracao_celula_fina'), 1)} N.
        </p>
        <p>
          A curva que o Inotsume calculou com esses mesmos parâmetros não bate com
          a nossa, porque o modelo dele é outro. Ele usa como largura o menor lado
          do contato e adianta o pico da pressão. Pondo isso na integral, e
          procurando os três números que ele não publica, reproduzo a curva dele
          com {n(AUTOR.tracao_rms_N, 1)} N e {n(AUTOR.afunda_rms_mm, 2)} mm de erro
          médio quadrático. O nosso código usa sempre a largura da roda. No solo
          lunar isso pesa pouco, porque lá k<sub>c</sub>/b é pequeno perto de k
          <sub>φ</sub>.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">04</span>
          <h2>Quanto um ajuste melhoraria</h2>
        </div>
        <p className="sec-intro">
          Isto é um estudo à parte: <b>nada daqui entrou no solo do rover</b>.
          Testei um ajuste simples, que multiplica a rigidez e K, e um flexível,
          em que os dois também mudam com a patinação. Cada célula traz o erro
          mediano da tração, sobre a carga, e o do afundamento.
        </p>
        <Tabela
          cab={['Ensaio', 'Ajuste', 'Sem ajuste', 'Nos mesmos pontos', 'Uma patinação de fora', 'Até 40 % prevê o resto']}
          linhas={FONTES.flatMap((k) =>
            ['simples', 'flexivel'].map((m) => [
              NOME[k],
              m === 'simples' ? 'simples' : 'flexível',
              par(ajuste('sem ajuste', 'original', '-', k)),
              par(ajuste('mesmos pontos', m, k)),
              par(ajuste('uma patinação de fora', m, k)),
              par(ajuste('patinação até 0,4 prevê o resto', m, k)),
            ]),
          )}
        />
        <p>
          Dentro do mesmo ensaio o ajuste ajuda, até para a outra carga. O risco
          aparece ao mudar de ensaio: levado para outra roda e outro solo, ele{' '}
          <b>
            piorou a tração em {R.transferencia.pioram} de {R.transferencia.total}{' '}
            casos
          </b>{' '}
          em relação a não ajustar.
        </p>
        <Tabela
          cab={['Ajustado em', 'Testado em', 'Sem ajuste', 'Simples', 'Flexível']}
          linhas={FONTES.flatMap((a) =>
            FONTES.filter((b) => b !== a).map((b) => [
              NOME[a],
              NOME[b],
              par(ajuste('sem ajuste', 'original', '-', b)),
              par(ajuste('outro ensaio', 'simples', a, b)),
              par(ajuste('outro ensaio', 'flexivel', a, b)),
            ]),
          )}
          texto={[1]}
        />
        <ul>
          <li>
            <b>Os multiplicadores não concordam.</b> O K certo seria{' '}
            {n(ajuste('mesmos pontos', 'simples', 'yoshida').mult_K, 1)} vez o do
            artigo em Yoshida e {n(ajuste('mesmos pontos', 'simples', 'mer').mult_K)}{' '}
            vezes em Zhou. Não há um fator que sirva para a Lua.
          </li>
          <li>
            <b>Uma coisa se repete:</b> a rigidez que cai com a patinação. O
            expoente deu {n(ajuste('mesmos pontos', 'flexivel', 'andy2').queda_rigidez, 1)}{' '}
            em Inotsume e {n(ajuste('mesmos pontos', 'flexivel', 'mer').queda_rigidez, 1)}{' '}
            em Zhou, e o afundamento de um prevê o do outro com{' '}
            {n(ajuste('outro ensaio', 'flexivel', 'andy2', 'mer').erro_afunda_pct)} %
            de erro. Se eu mexer no modelo um dia, começo por aí. Em Yoshida não
            dá para ver isso: falta a carga do afundamento.
          </li>
        </ul>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">05</span>
          <h2>Onde vale e onde não vale</h2>
        </div>
        <p className="sec-intro">
          Erro mediano com sinal, por faixa de patinação: tração / afundamento.
        </p>
        <Tabela
          cab={['Patinação', ...FONTES.map((k) => NOME[k])]}
          linhas={[0, 0.2, 0.5].map((d) => [FAIXA[d], ...FONTES.map((k) => `${faixa(k, 'tracao', d)} / ${faixa(k, 'afundamento', d)}`)])}
        />
        <Tabela
          cab={['Grandeza', 'O que os ensaios cobrem', 'O que o explorador usa', 'Situação']}
          linhas={[
            ['Carga por roda, Terra', '24,5 a 135 N', `${A.terra_dentro} de ${A.projetos} projetos dentro`, 'coberta'],
            ['Carga por roda, Lua', '24,5 a 135 N', `${n(A.lua_min, 1)} a ${n(A.lua_max, 1)} N`, 'fora: extrapolação'],
            ['Raio da roda', '90, 131 e 160 mm', '50 a 150 mm', 'abaixo de 90 mm, fora (o Pragyan tem 85)'],
            ['Patinação', '0 a 91 %', `mediana de ${n(100 * A.patina_limite_lua)} % no limite da rampa lunar`, 'coberta, mas é onde o afundamento mais erra'],
            ['Gravidade', 'só a da Terra', 'Lua e Terra', 'a da Lua não foi testada'],
          ]}
          texto={[1, 2, 3]}
        />
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">06</span>
          <h2>E a conclusão sobre o raio?</h2>
        </div>
        <p className="sec-intro">
          O explorador diz que o raio da roda é o que mais ajuda. Os três ensaios{' '}
          <b>não provam nem derrubam isso</b>: de um para o outro mudam o solo, a
          carga e a garra junto com o raio.
        </p>
        <p>
          O que dá para testar é se a conclusão resiste aos erros que achei. Repeti
          a roda única no solo lunar, com 3 a 13 N, em três versões. Na segunda, a
          rigidez cai com a patinação como Inotsume ajustou para 66 N; levar isso
          para a Lua é suposição minha. Na terceira, tiro os dois termos
          numéricos. Nas três versões, a tração cresceu com o
          raio em <b>todos os {R.raio_resumo.atual.casos} casos</b> de carga e
          patinação.
        </p>
        <figure className="shot">
          <Legenda
            itens={[
              {nome: SOLO.atual, cor: AZUL},
              {nome: SOLO.amolecido, cor: OCRE},
              {nome: SOLO.sem_numericos, cor: 'var(--ink-mid)', tracejada: '5 4'},
            ]}
          />
          <div style={{maxWidth: 420, margin: '0 auto'}}>
            <div style={{color: 'var(--ink)', fontWeight: 600, fontSize: '0.92rem'}}>Tração sobre a carga (%)</div>
            <Grafico
              titulo="Tração sobre a carga por raio da roda, em três versões do solo lunar. Nas três, cresce com o raio."
              x={{de: 0.05, ate: 0.15, passo: 0.025, escala: 1000, nome: 'raio da roda (mm)'}}
              y={{de: 0, ate: 60, passo: 10}}
              linhas={[
                {pts: raio('atual'), cor: AZUL},
                {pts: raio('amolecido'), cor: OCRE},
                {pts: raio('sem_numericos'), cor: 'var(--ink-mid)', tracejada: '5 4'},
              ]}
            />
          </div>
          <figcaption>Solo lunar do projeto do LRV, 7 N por roda (o Pragyan na Lua), 69 mm de largura e 65 % de patinação.</figcaption>
        </figure>
        <p>
          O raio também continua na frente da largura e da massa. A tabela mostra
          quanto a tração sobre a carga muda, em pontos percentuais, quando cada
          um percorre a faixa do explorador e o resto fica no Pragyan. Os três
          números são para 20, 40 e 65 % de patinação.
        </p>
        <Tabela
          cab={['Solo', 'Raio, 50 a 150 mm', 'Largura, 40 a 150 mm', 'Massa, 10 a 50 kg']}
          linhas={Object.keys(SOLO).map((s) => [SOLO[s], alav(s, 'raio'), alav(s, 'largura'), alav(s, 'massa')])}
        />
        <p>
          <b>Fico com a ordem, não com os graus.</b> “Roda maior ajuda mais” resiste
          ao que testei. Já “sobe 17°” depende de números que este modelo não
          acerta, e na Lua o amortecimento ainda ajuda a subir. Para fechar a questão falta um ensaio com dois raios, no mesmo
          solo, com menos de 15 N.
        </p>
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">07</span>
          <h2>Limites desta comparação</h2>
        </div>
        <ul>
          <li>São só três solos, e nenhum em gravidade reduzida.</li>
          <li>
            Os cortes de 60 % de erro e de sinal trocado são escolha minha.
          </li>
          <li>
            Rodei com a borda da roda a 2 cm/s, a velocidade do Inotsume. Os
            outros dois artigos não entraram com a velocidade deles.
          </li>
          <li>
            Na Fig. 6 de Yoshida não há legenda para as cruzes. Associei cada cor
            à carga da curva mais próxima e resumi a nuvem em faixas de 10 % de
            patinação.
          </li>
          <li>
            Os números do ajuste e das versões sem retorno elástico ou sem
            amortecimento saem da integral, não do banco.
          </li>
        </ul>
        <h3>Ensaios que ficaram de fora</h3>
        <Tabela cab={['Ensaio', 'Motivo']} linhas={DESCARTADOS} texto={[1]} />
      </section>

      <section>
        <div className="sec-head">
          <span className="sec-num">08</span>
          <h2>Como refazer</h2>
        </div>
        <div className="code-block">
          <div className="fname">de gdjolt/</div>
          <pre>
            <code>{`JOLT_ROOT=build/abi bash tools/build_probe.sh rover_probe
python3 tools/validacao_solo/refazer.py    # roda, compara, ajusta e grava; retoma se parar`}</code>
          </pre>
        </div>
        <p>
          O erro de cada ponto, com o comando que o gerou, está em{' '}
          <code>tools/validacao_solo/dados/comparacao.csv</code>.
        </p>
      </section>

      <section className="refs">
        <div className="sec-head">
          <span className="sec-num">↗</span>
          <h2>Fontes</h2>
        </div>
        <div className="rgrp">
          <h3>Ensaios usados</h3>
          {FONTES.map((k) => (
            <a key={k} href={R.fontes[k].link} target="_blank" rel="noopener noreferrer">
              <span className="rd">{R.fontes[k].referencia}</span>
              <span className="rk">↗ pdf</span>
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}
