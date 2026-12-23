import React, {useEffect, useState} from 'react';

const slug = (t) =>
  t
    .normalize('NFD')
    .replace(/[^\w\s-]/g, '')
    .trim()
    .toLowerCase()
    .replace(/\s+/g, '-');

/**
 * "Nesta página" dos dossiês e sprints. Os títulos deles vivem em componentes
 * React, e o Docusaurus só monta sumário de título escrito em Markdown; aqui os
 * h2 já renderizados ganham âncora e entram na lista.
 */
export default function Sumario() {
  const [itens, setItens] = useState([]);
  const [atual, setAtual] = useState(0);

  useEffect(() => {
    const titulos = [...document.querySelectorAll('.theme-doc-markdown h2')];
    const usados = new Set();
    titulos.forEach((h) => {
      let id = h.id || slug(h.textContent);
      while (usados.has(id)) {
        id += '-2';
      }
      usados.add(id);
      h.id = id;
    });
    setItens(titulos.map((h) => ({id: h.id, texto: h.textContent})));
    const pedido = decodeURIComponent(window.location.hash.slice(1));
    if (pedido && usados.has(pedido)) {
      document.getElementById(pedido).scrollIntoView();
    }
    const rolar = () => {
      let i = 0;
      titulos.forEach((h, k) => {
        if (h.getBoundingClientRect().top < window.innerHeight * 0.3) {
          i = k;
        }
      });
      setAtual(i);
    };
    rolar();
    window.addEventListener('scroll', rolar, {passive: true});
    return () => window.removeEventListener('scroll', rolar);
  }, []);

  if (!itens.length) {
    return null;
  }
  return (
    <nav className="sumario" aria-label="Nesta página">
      <p>Nesta página</p>
      <ul>
        {itens.map(({id, texto}, i) => (
          <li key={id}>
            <a href={`#${id}`} aria-current={i === atual ? 'true' : undefined}>
              {texto}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
