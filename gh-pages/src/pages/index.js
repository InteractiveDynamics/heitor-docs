import clsx from 'clsx';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {usePluginData} from '@docusaurus/useGlobalData';
import Layout from '@theme/Layout';
import styles from './index.module.css';

/**
 * Índice das frentes de trabalho. Adicionar/atualizar uma frente é só editar
 * este array — a home acompanha. `status: 'ativa'` ganha o botão cheio; qualquer
 * outro valor vira "planejada". `cena` é a parada da câmera (PARADAS, em
 * src/cena/cena.js) quando a seção da frente está na tela.
 */
const FRENTES = [
  {
    titulo: 'Estudos & notas',
    desc: 'Explorações e notas de aprendizado avulsas — como o dossiê do sandbox no Godot.',
    status: 'ativa',
    to: '/docs/notas/dossie-godot',
    cena: 'notas',
  },
  {
    titulo: 'Dinâmica multicorpo (C++)',
    desc: 'Corpos rígidos, juntas e constraints — do paradigma (e dos limites do Jolt no Godot) ao modelo rigoroso.',
    status: 'ativa',
    to: '/docs/multicorpo/visao-geral',
    cena: 'multicorpo',
  },
  {
    titulo: 'Powertrain e tração',
    desc: 'Motor → transmissão → roda → força de tração via torque.',
    status: 'ativa',
    to: '/docs/powertrain/visao-geral',
    cena: 'powertrain',
  },
  {
    titulo: 'Suspensão',
    desc: 'Modelo mola-amortecedor e configuração rocker-bogie pra rovers.',
    status: 'ativa',
    to: '/docs/suspensao/visao-geral',
    cena: 'suspensao',
  },
  {
    titulo: 'Contrato de API',
    desc: 'Interface entre o modelo veicular e a camada ExoPhysics/plataforma.',
    status: 'planejada',
    to: '/docs/api-contrato/visao-geral',
    cena: 'api',
  },
  {
    titulo: 'Integração roda–solo',
    desc: 'Contato roda–solo por raycast (força-baseado), isolado numa fronteira de API pronta pra ExoPhysics.',
    status: 'ativa',
    to: '/docs/roda-solo/visao-geral',
    cena: 'solo',
  },
  {
    titulo: 'Validação comparativa',
    desc: 'Comparação com Chrono e SCM, com métricas quantitativas.',
    status: 'planejada',
    to: '/docs/validacao/visao-geral',
    cena: 'validacao',
  },
];

const ATIVAS = FRENTES.filter((f) => f.status === 'ativa').length;

/** Seção da home. `cena` diz ao Palco onde a câmera para. */
function Secao({cena, className, id, children}) {
  return (
    <section className={clsx(styles.secao, className)} id={id} data-cena={cena}>
      <div className={styles.wrap}>
        <div className={styles.col}>{children}</div>
      </div>
    </section>
  );
}

function Status({ativa}) {
  return <span className={clsx(styles.status, !ativa && styles.planejada)}>{ativa ? 'ativa' : 'planejada'}</span>;
}

export default function Home() {
  const {siteConfig} = useDocusaurusContext();
  // Calculada no build por plugins/ultima-doc.js: sempre a doc mais recente.
  const ultima = usePluginData('ultima-doc');
  return (
    <Layout
      title={siteConfig.title}
      description="Documentação das frentes de trabalho do meu PIBIC em dinâmica veicular.">
      <main>
        <Secao cena="inicio" className={styles.hero}>
          <p className={styles.sobre}>Iniciação Científica · Dinâmica veicular</p>
          <h1>A documentação viva das minhas frentes de trabalho.</h1>
          <p className={styles.lede}>
            Este é o ponto de partida. Começou com um sandbox de carro no Godot
            pra ganhar intuição e já cresceu pros <strong>fundamentos</strong> —
            powertrain, torque e suspensão. À medida que cada frente avança, do
            modelo multicorpo em C++ à validação contra o Chrono, a documentação
            correspondente aparece aqui.
          </p>
          <div className={styles.acoes}>
            <Link className={clsx(styles.botao, styles.cheio)} to={ultima.permalink}>
              Última publicação · {ultima.titulo}
            </Link>
            <Link className={styles.botao} to="/docs/notas/dossie-godot">
              Primeiro dossiê
            </Link>
            <Link className={styles.botao} to="/docs/roadmaps">
              Sprints semanais
            </Link>
            <Link className={styles.botao} to="/docs/intro">
              Ver índice de frentes
            </Link>
          </div>
          <dl className={styles.ficha}>
            <div>
              <dt>documentação</dt>
              <dd>viva</dd>
            </div>
            <div>
              <dt>frentes</dt>
              <dd>{FRENTES.length} mapeadas</dd>
            </div>
            <div>
              <dt>publicadas</dt>
              <dd>{ATIVAS}</dd>
            </div>
            <div>
              <dt>foco</dt>
              <dd>dinâmica veicular</dd>
            </div>
          </dl>
        </Secao>

        <Secao cena="notas" className={styles.indice} id="frentes">
          <h2>{FRENTES.length} frentes mapeadas</h2>
          <p>
            Cada frente vira uma seção que cresce com o tempo — das explorações
            iniciais pra pegar intuição até a documentação técnica densa do
            modelo de verdade. As marcadas como <b>planejadas</b> já têm a
            estrutura pronta, esperando conteúdo.
          </p>
          {['ativa', 'planejada'].map((grupo) => (
            <div key={grupo}>
              <h3>{grupo}</h3>
              <ul className={styles.atalhos}>
                {FRENTES.filter((f) => (grupo === 'ativa') === (f.status === 'ativa')).map((f) => (
                  <li key={f.cena}>
                    <a href={`#frente-${f.cena}`}>{f.titulo}</a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </Secao>

        {FRENTES.map((f) => {
          const ativa = f.status === 'ativa';
          return (
            <Secao key={f.cena} cena={f.cena} className={styles.frente} id={`frente-${f.cena}`}>
              <h2>{f.titulo}</h2>
              <p>{f.desc}</p>
              <div className={styles.acoes}>
                <Link className={clsx(styles.botao, ativa && styles.cheio)} to={f.to} aria-label={`${ativa ? 'Abrir a frente' : 'Ver escopo'}: ${f.titulo}`}>
                  {ativa ? 'Abrir a frente' : 'Ver escopo'}
                </Link>
                <Status ativa={ativa} />
              </div>
            </Secao>
          );
        })}

        <Secao cena="sprints" className={styles.sprints} id="sprints">
          <h2>Sprints semanais</h2>
          <p>Roadmaps de cada semana, do mais recente ao mais antigo.</p>
          <ol>
            {ultima.sprints.map((s) => (
              <li key={s.permalink}>
                <Link to={s.permalink}>
                  <span>{s.periodo}</span>
                  {s.tema}
                </Link>
              </li>
            ))}
          </ol>
        </Secao>
        <div className={styles.fecho} data-cena="fim" />
      </main>
    </Layout>
  );
}
