// @ts-check
// `@type` JSDoc annotations allow editor autocompletion and type checking
// (when paired with `@ts-check`).
// See: https://docusaurus.io/docs/api/docusaurus-config

import {themes as prismThemes} from 'prism-react-renderer';

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX...)

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'PIBIC',
  tagline: 'Documentação do meu projeto de Iniciação Científica',
  favicon: 'img/favicon.svg',

  // Future flags, see https://docusaurus.io/docs/api/docusaurus-config#future
  future: {
    // v4 desligado de propósito: com ele ligado, o Docusaurus 3.10.1 deixa de
    // processar as admonitions (`:::tip`, `:::info`) e elas aparecem como texto
    // cru nas páginas .md. Religar só depois de conferir que isso foi corrigido.
    v4: false,
  },

  // URL de produção do site (GitHub Pages)
  url: 'https://interactivedynamics.github.io',
  // baseUrl = '/<nome-do-repo>/' para GitHub Pages de projeto
  baseUrl: '/heitor-docs/',

  // Configuração de deploy no GitHub Pages.
  organizationName: 'InteractiveDynamics', // usuário/org do GitHub
  projectName: 'heitor-docs', // nome do repositório
  deploymentBranch: 'gh-pages',

  onBrokenLinks: 'throw',
  markdown: {
    hooks: {
      onBrokenMarkdownLinks: 'warn',
    },
  },

  // Metadados de idioma (define <html lang="pt-BR">)
  i18n: {
    defaultLocale: 'pt-BR',
    locales: ['pt-BR'],
  },

  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          sidebarPath: './sidebars.js',
          // Link "editar esta página" apontando pro seu repo
          editUrl:
            'https://github.com/HeitorM50/pibic-docs/tree/main/',
        },
        blog: {
          showReadingTime: true,
          blogTitle: 'Diário de bordo',
          blogDescription: 'Registro do andamento do PIBIC',
          feedOptions: {
            type: ['rss', 'atom'],
            xslt: true,
          },
          editUrl:
            'https://github.com/HeitorM50/pibic-docs/tree/main/',
          onInlineTags: 'warn',
          onInlineAuthors: 'warn',
          onUntruncatedBlogPosts: 'warn',
        },
        theme: {
          customCss: [
            './src/css/custom.css',
            './src/css/dossie.css',
            './src/css/roadmap.css',
            './src/css/tecnica.css',
            './src/css/multicorpo.css',
            './src/css/jolt-godot.css',
            // Por último: palco, topo das páginas e leitura, sobre os anteriores.
            './src/css/leitura.css',
          ],
        },
      }),
    ],
  ],

  clientModules: ['./src/cena/rota.js'],

  // Descobre a doc publicada por último (home e rota /ultima) e lista as sprints.
  plugins: ['./plugins/ultima-doc.js'],

  // Fontes do design system: família IBM Plex (Sans Condensed títulos, Sans corpo, Mono dados)
  stylesheets: [
    'https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@500;600;700&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=IBM+Plex+Mono:wght@400;500&display=swap',
  ],
  headTags: [
    {tagName: 'meta', attributes: {name: 'theme-color', content: '#100e0c'}},
    {
      tagName: 'link',
      attributes: {rel: 'preconnect', href: 'https://fonts.googleapis.com'},
    },
    {
      tagName: 'link',
      attributes: {
        rel: 'preconnect',
        href: 'https://fonts.gstatic.com',
        crossorigin: 'anonymous',
      },
    },
  ],

  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      // Card social (opcional, troque a imagem quando quiser)
      image: 'img/card-social.png',
      // A estética é um painel escuro de telemetria — modo escuro fixo.
      colorMode: {
        defaultMode: 'dark',
        disableSwitch: true,
        respectPrefersColorScheme: false,
      },
      navbar: {
        title: 'PIBIC',
        hideOnScroll: false,
        logo: {
          alt: 'Logo do projeto',
          src: 'img/logo.svg',
        },
        items: [
          {
            type: 'docSidebar',
            sidebarId: 'tutorialSidebar',
            position: 'left',
            label: 'Documentação',
          },
          {to: '/ultima', label: 'Última publicação', position: 'left'},
          {to: '/docs/roadmaps', label: 'Sprints semanais', position: 'left'},
          {to: '/blog', label: 'Diário de bordo', position: 'left'},
          {
            href: 'https://github.com/HeitorM50/pibic-docs',
            label: 'GitHub',
            position: 'right',
          },
        ],
      },
      footer: {
        style: 'dark',
        links: [
          {
            title: 'Documentação',
            items: [
              {
                label: 'Índice de frentes',
                to: '/docs/intro',
              },
              {
                label: 'Sprints semanais',
                to: '/docs/roadmaps',
              },
              {
                label: 'Estudos & notas',
                to: '/docs/notas/dossie-godot',
              },
              {
                label: 'Diário de bordo',
                to: '/blog',
              },
            ],
          },
          {
            title: 'Links',
            items: [
              {
                label: 'GitHub',
                href: 'https://github.com/HeitorM50/pibic-docs',
              },
            ],
          },
        ],
        copyright: `PIBIC · Dinâmica veicular · ${new Date().getFullYear()} Heitor M.<br><small>Modelo do rover: Pragyan, do <a href="https://github.com/OmniLRS/OmniLRS" target="_blank" rel="noopener noreferrer">OmniLRS</a> (BSD 3-Clause)</small>`,
      },
      prism: {
        theme: prismThemes.oneDark,
        darkTheme: prismThemes.oneDark,
      },
    }),
};

export default config;
