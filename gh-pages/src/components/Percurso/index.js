import React, {useEffect, useRef} from 'react';
import {CAPA} from '@site/src/cena/paradas';

const chao = (x) => 15 + Math.sin(x * 0.011) * 2.6 + Math.sin(x * 0.027 + 1) * 1.7 + Math.sin(x * 0.061) * 0.7;

/** Progresso de leitura: o rocker-bogie da marca anda por uma linha de terreno. */
export default function Percurso() {
  const faixa = useRef(null);
  const linha = useRef(null);
  const mini = useRef(null);

  useEffect(() => {
    let total = 0;
    const rolar = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const barra = document.querySelector('.navbar')?.offsetHeight ?? 0;
      const capa = document.querySelector(CAPA);
      const topo = Math.max(barra, capa ? capa.getBoundingClientRect().bottom : barra);
      const p = Math.min(1, window.scrollY / Math.max(1, document.documentElement.scrollHeight - h));
      const x = 16 + p * (w - 48);
      faixa.current.style.transform = `translateY(${Math.min(topo, h)}px)`;
      mini.current.style.transform = `translate(${x - 14}px,${chao(x) - 24.5}px) rotate(${Math.atan2(chao(x + 12) - chao(x - 12), 24)}rad)`;
      linha.current.lastChild.style.strokeDasharray = `${(total * x) / w} ${total}`;
    };
    const desenhar = () => {
      const w = window.innerWidth;
      let d = '';
      for (let x = 0; x <= w + 8; x += 8) {
        d += `${x ? 'L' : 'M'}${x} ${chao(x).toFixed(1)}`;
      }
      linha.current.setAttribute('viewBox', `0 0 ${w} 24`);
      linha.current.childNodes.forEach((n) => n.setAttribute('d', d));
      total = linha.current.lastChild.getTotalLength();
      rolar();
    };
    desenhar();
    const obs = new ResizeObserver(desenhar);
    obs.observe(document.body);
    window.addEventListener('scroll', rolar, {passive: true});
    window.addEventListener('pagina-pronta', desenhar);
    return () => {
      obs.disconnect();
      window.removeEventListener('scroll', rolar);
      window.removeEventListener('pagina-pronta', desenhar);
    };
  }, []);

  return (
    <div ref={faixa} className="percurso" aria-hidden="true">
      <svg ref={linha} preserveAspectRatio="none">
        <path className="chao" />
        <path className="feito" />
      </svg>
      <svg ref={mini} className="mini" viewBox="0 0 64 56">
        <g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round">
          <rect x="5" y="11" width="54" height="10" rx="2" fill="currentColor" />
          <path d="M11 45 25 27 43 33M33 45 43 33 53 45M25 21v6" strokeWidth="4.5" />
        </g>
        <g fill="var(--bg)" stroke="currentColor" strokeWidth="4">
          <circle cx="11" cy="47" r="7" />
          <circle cx="32" cy="47" r="7" />
          <circle cx="53" cy="47" r="7" />
        </g>
      </svg>
    </div>
  );
}
