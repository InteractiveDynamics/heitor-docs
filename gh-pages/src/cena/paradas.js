// Qual enquadramento da cena cada página usa. As chaves são trechos do caminho,
// do mais específico para o mais geral; os nomes são os de PARADAS em cena.js.
const POR_CAMINHO = [
  ['/docs/multicorpo/pragyan', 'inicio'],
  ['/docs/multicorpo/constraints-e-jolt', 'multicorpo'],
  ['/docs/multicorpo/rocker', 'suspensao'],
  ['/docs/multicorpo/visao-geral', 'multicorpo'],
  ['/docs/multicorpo', 'doc'],
  ['/docs/notas', 'notas'],
  ['/docs/powertrain', 'powertrain'],
  ['/docs/suspensao', 'suspensao'],
  ['/docs/api-contrato', 'api'],
  ['/docs/roda-solo', 'solo'],
  ['/docs/validacao', 'validacao'],
  ['/docs/roadmaps', 'sprint'],
  ['/docs/category/dinamica', 'multicorpo'],
  ['/docs/category/powertrain', 'powertrain'],
  ['/docs/category/suspens', 'suspensao'],
  ['/docs/category/contrato', 'api'],
  ['/docs/category/integra', 'solo'],
  ['/docs/category/valida', 'validacao'],
  ['/docs', 'indice'],
];

export function paradaDaPagina(caminho) {
  const achou = POR_CAMINHO.find(([trecho]) => caminho.includes(trecho));
  return achou ? achou[1] : 'indice';
}

/** O topo de uma página de documentação, em qualquer um dos formatos do site. */
export const CAPA =
  '.hero-block, .rm-hero, .theme-doc-markdown > header, [class*="generatedIndexPage"] > header';
