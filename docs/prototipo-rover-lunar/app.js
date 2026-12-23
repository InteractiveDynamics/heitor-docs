const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches, palco = $('.palco');
let cena = null, view = null, secoes = [];

/* ---------- rolagem → parada da câmera e posição do rover ---------- */
function rolar() {
  const y = scrollY, h = innerHeight;
  if (!view) return;
  if (view.classList.contains('doc')) {
    const capa = $('.capa', view), fim = capa.offsetHeight, fora = y > fim + 40, total = document.documentElement.scrollHeight - h;
    palco.classList.toggle('fora', fora);
    cena?.ligar(!fora);
    const p = view.dataset.parada; if (!fora) cena?.ir(p, p, 0, 4 + Math.min(y, fim) / fim * 1.1);
    percurso(Math.min(1, y / Math.max(1, total)));
    let at = 0; const tit = $$('h2[id]', view); tit.forEach((t, i) => { if (t.getBoundingClientRect().top < h * .3) at = i; });
    $$('.sumario a', view).forEach((a, i) => i === at ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  } else if (view.id === 'v-inicio') {
    palco.classList.remove('fora'); cena?.ligar(true);
    const m = y + h * .5; let i = 0; while (i < secoes.length - 1 && secoes[i + 1].meio <= m) i++;
    const a = secoes[i], b = secoes[i + 1] || a, t = b === a ? 0 : (m - a.meio) / (b.meio - a.meio);
    // cada seção segura a câmera no centro e só troca no meio do caminho
    cena?.ir(a.de, b.de, Math.max(0, Math.min(1, (t - .28) / .44)), (i + Math.max(0, t)) * 1.12);
  }
}
function mede() { if (view?.id === 'v-inicio') secoes = $$('[data-de]', view).map(e => ({ de: e.dataset.de, meio: e.offsetTop + Math.min(e.offsetHeight, innerHeight * 1.1) / 2 })); desenhaPercurso(); rolar(); }

/* ---------- percurso de leitura: o rover de perfil anda no terreno ---------- */
const chao = x => 15 + Math.sin(x * .011) * 2.6 + Math.sin(x * .027 + 1) * 1.7 + Math.sin(x * .061) * .7;
function desenhaPercurso() {
  const s = view && $('.percurso svg', view); if (!s) return;
  const w = innerWidth; let d = ''; for (let x = 0; x <= w; x += 8) d += (x ? 'L' : 'M') + x + ' ' + chao(x).toFixed(1);
  s.setAttribute('viewBox', `0 0 ${w} 24`); $$('path', s).forEach(p => p.setAttribute('d', d)); s.dataset.t = $('.feito', s).getTotalLength();
}
function percurso(p) {
  const s = $('.percurso svg', view), m = $('.mini', view), w = innerWidth, x = 16 + p * (w - 48), t = +s.dataset.t || w;
  const g = Math.atan2(chao(x + 12) - chao(x - 12), 24);
  m.style.transform = `translate(${x - 14}px,${chao(x) - 24.5}px) rotate(${g}rad)`;
  $('.feito', s).style.strokeDasharray = `${t * x / w} ${t}`;
}

/* ---------- rotas por # ---------- */
const VIEWS = ['inicio', 'lua', 'sprint', 'indice', 'comparar'];
function rota() {
  const id = location.hash.slice(1) || 'inicio', alvo = VIEWS.includes(id) ? null : document.getElementById(id);
  const nova = alvo?.closest('.view') || (alvo ? view : null) || $('#v-' + (VIEWS.includes(id) ? id : 'inicio')), troca = nova !== view;
  const aplica = () => {
    if (troca) { $$('.view').forEach(v => v.classList.toggle('on', v === nova)); view = nova; document.body.dataset.view = nova.id.slice(2); }
    if (alvo) alvo.scrollIntoView({ behavior: 'instant' }); else scrollTo({ top: 0, behavior: 'instant' });
    mede(); if (troca) cena?.saltar();
  };
  $('.menu').open = innerWidth >= 900;
  $$('.modo a').forEach((a, i) => (i === 1) === (nova.id === 'v-comparar') ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  if (troca && view && !calmo && document.startViewTransition) document.startViewTransition(aplica); else aplica();
}
addEventListener('hashchange', rota);
addEventListener('scroll', rolar, { passive: true });
addEventListener('resize', () => { $('.menu').open = innerWidth >= 900; mede(); });
document.fonts?.ready.then(mede);
if (innerWidth < 1000) $$('.ladomob').forEach(d => d.open = false);
$$('.par input').forEach(i => i.addEventListener('input', () => i.parentElement.style.setProperty('--c', i.value + '%')));
if (matchMedia('(pointer:fine)').matches && !calmo) addEventListener('pointermove', e => cena?.rato(e.clientX / innerWidth - .5, .5 - e.clientY / innerHeight), { passive: true });
rota();

/* ---------- a cena entra depois do conteúdo; sem WebGL2 ou com movimento reduzido fica a imagem ---------- */
const temGL = (() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } })();
if (temGL && !calmo) addEventListener('load', () => setTimeout(async () => {
  try {
    const { criarCena } = await import('./cena.js');
    cena = criarCena($('#cena')); window.__cena = cena; rolar();
    if (view.id !== 'v-inicio' || scrollY > 200) cena.saltar();
    palco.classList.add('viva');
  } catch (e) { console.error('Cena 3D indisponível:', e); }
}, 60), { once: true });
