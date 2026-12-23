import React, {useEffect, useRef} from 'react';
import clsx from 'clsx';
import {useLocation} from '@docusaurus/router';
import useBaseUrl from '@docusaurus/useBaseUrl';
import {CAPA, paradaDaPagina} from '@site/src/cena/paradas';

/**
 * A cena do rover, atrás do conteúdo. Na home acompanha a rolagem inteira (cada
 * seção com `data-cena` é uma parada); nas docs aparece só atrás do topo.
 *
 * O 3D entra depois do carregamento. Sem JavaScript, sem WebGL2 ou com
 * movimento reduzido fica a imagem parada.
 */
export default function Palco() {
  const canvas = useRef(null);
  const palco = useRef(null);
  const {pathname} = useLocation();
  const base = useBaseUrl('/');
  const imagem = useBaseUrl('/img/rover-parado.jpg');
  const home = pathname === base || `${pathname}/` === base;
  const ativo = home || pathname.startsWith(`${base}docs`);

  useEffect(() => {
    let cena = null;
    let morto = false;
    let secoes = [];
    let capa = null;
    const el = palco.current;

    const rolar = () => {
      const y = window.scrollY;
      const h = window.innerHeight;
      if (secoes.length) {
        el.classList.remove('fora');
        cena?.ligar(true);
        const m = y + h * 0.5;
        let i = 0;
        while (i < secoes.length - 1 && secoes[i + 1].meio <= m) {
          i++;
        }
        const a = secoes[i];
        const b = secoes[i + 1] || a;
        const t = b === a ? 0 : (m - a.meio) / (b.meio - a.meio);
        // A câmera segura no centro de cada seção e troca no meio do caminho.
        cena?.ir(a.de, b.de, Math.max(0, Math.min(1, (t - 0.28) / 0.44)), (i + Math.max(0, t)) * 1.12);
      } else if (capa) {
        const fim = capa.getBoundingClientRect().bottom + y;
        const fora = y > fim;
        el.classList.toggle('fora', fora);
        cena?.ligar(!fora);
        if (!fora) {
          const p = paradaDaPagina(window.location.pathname);
          cena?.ir(p, p, 0, 4 + (y / fim) * 1.1);
        }
      } else {
        cena?.ligar(false);
      }
    };
    const medir = () => {
      const h = window.innerHeight;
      secoes = [...document.querySelectorAll('[data-cena]')].map((s) => ({
        de: s.dataset.cena,
        meio: s.getBoundingClientRect().top + window.scrollY + Math.min(s.offsetHeight, h * 1.1) / 2,
      }));
      capa = document.querySelector(CAPA);
      if (capa) {
        // A sidebar e o sumário começam onde o topo termina.
        const pai = document.querySelector('.main-wrapper').getBoundingClientRect().top;
        document.documentElement.style.setProperty('--capa', `${Math.round(capa.getBoundingClientRect().bottom - pai)}px`);
      }
      rolar();
    };
    const rato = (e) => cena?.rato(e.clientX / window.innerWidth - 0.5, 0.5 - e.clientY / window.innerHeight);

    const obs = new ResizeObserver(medir);
    obs.observe(document.body);
    window.addEventListener('scroll', rolar, {passive: true});
    window.addEventListener('resize', medir);
    window.addEventListener('pagina-pronta', medir);
    medir();

    const calmo = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const comecar = async () => {
      try {
        if (calmo || !document.createElement('canvas').getContext('webgl2')) {
          return;
        }
        const {criarCena} = await import('@site/src/cena/cena');
        if (morto) {
          return;
        }
        cena = criarCena(canvas.current);
        medir();
        if (!secoes.length || window.scrollY > 200) {
          cena.saltar();
        }
        el.classList.add('viva');
        if (window.matchMedia('(pointer: fine)').matches) {
          window.addEventListener('pointermove', rato, {passive: true});
        }
      } catch (erro) {
        console.error('Cena 3D indisponível:', erro);
      }
    };
    let espera;
    const agendar = () => {
      espera = setTimeout(comecar, 80);
    };
    if (document.readyState === 'complete') {
      agendar();
    } else {
      window.addEventListener('load', agendar, {once: true});
    }
    return () => {
      morto = true;
      clearTimeout(espera);
      obs.disconnect();
      cena?.destruir();
      window.removeEventListener('load', agendar);
      window.removeEventListener('scroll', rolar);
      window.removeEventListener('resize', medir);
      window.removeEventListener('pagina-pronta', medir);
      window.removeEventListener('pointermove', rato);
    };
  }, []);

  return (
    <div ref={palco} className={clsx('palco', !ativo && 'apagado')} aria-hidden="true">
      <img src={imagem} alt="" />
      <canvas ref={canvas} />
      <div className="veu" />
    </div>
  );
}
