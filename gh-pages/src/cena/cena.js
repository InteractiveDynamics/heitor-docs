// Cena única: o Pragyan anda pelo regolito conforme a rolagem.
// A suspensão é resolvida pela altura do terreno em cada roda (rocker, bogie e média do diferencial).
import * as T from 'three';
import MALHA from './malha.json';

const PASSO = { roda: 0.085, x: 0.34, y: -0.156, z: [0.3532, -0.0127, -0.3268] };
const PR = [0.217, 0.048, 0.017], PB = [0.2466, -0.058, -0.163];
const lerp = (a, b, t) => a + (b - a) * t, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const suave = t => t * t * (3 - 2 * t);

/* ---------- terreno ---------- */
const hash = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
function ruido(x, y) {
  const i = Math.floor(x), j = Math.floor(y), u = suave(x - i), v = suave(y - j);
  return lerp(lerp(hash(i, j), hash(i + 1, j), u), lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v) * 2 - 1;
}
// [x, z, raio, profundidade]
const CRATERAS = [[1.7, 1.6, .75, .16], [-1.9, 3.2, 1.0, .22], [-.75, 5.6, .55, .1], [2.4, 6.2, 1.3, .28], [-2.6, 8.6, 1.4, .3], [.5, 7.6, .42, .075],
  [1.5, 10.2, .6, .13], [-1.4, 12.2, .8, .17], [2.8, 13.4, 1.5, .3], [-3.6, .2, 1.3, .25], [3.8, -1.6, 1.4, .3], [-.9, -2.2, .5, .1], [-2.2, 16.5, 1.2, .25], [1.3, 17.5, .9, .2]];
for (let k = 0; k < 46; k++) { const r = .12 + hash(k, 3) * .28; CRATERAS.push([(hash(k, 1) - .5) * 9, hash(k, 2) * 24 - 5, r, r * .2]); }
function altura(x, z) {
  let h = ruido(x * .45 + 9, z * .45) * .07 + ruido(x * 1.3, z * 1.3 + 5) * .022 + ruido(x * 4.1, z * 4.1) * .005;
  for (const [cx, cz, r, p] of CRATERAS) {
    const dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
    if (d2 > r * r * 3.2) continue;
    const d = Math.sqrt(d2) / r;
    h += d < 1 ? -p * (1 - d * d) + p * .28 * d * d * d : p * .28 * Math.exp(-(d - 1) * 5);
  }
  const longe = Math.max(0, Math.hypot(x, (z - 6) * .8) - 14);
  return h + longe * .05 * (1 + ruido(x * .06 + 3, z * .06) * 1.6) + Math.min(longe, 6) * .05 * ruido(x * .3, z * .3);
}

function malhaTerreno(xs, zs, desce) {
  const nx = xs.length, nz = zs.length, p = new Float32Array(nx * nz * 3), idx = new Uint32Array((nx - 1) * (nz - 1) * 6);
  let k = 0;
  for (const z of zs) for (const x of xs) { p[k++] = x; p[k++] = altura(x, z) - (desce && Math.abs(x) < 6.8 && z > -5.8 && z < 21.8 ? .25 : 0); p[k++] = z; }
  k = 0;
  for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
    idx[k++] = a; idx[k++] = c; idx[k++] = b; idx[k++] = b; idx[k++] = c; idx[k++] = d;
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setIndex(new T.BufferAttribute(idx, 1)); g.computeVertexNormals();
  return g;
}
const faixa = (a, b, n, f = t => t) => Array.from({ length: n }, (_, i) => lerp(a, b, f(i / (n - 1))));

// Textura periódica com o gradiente do grão fino: normal em RG, altura em B.
function texturaGrao(N = 256) {
  const h = new Float32Array(N * N);
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const mancha = (cx, cy, r, a) => { const R = Math.ceil(r); for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) { const d = Math.hypot(x, y) / r; if (d < 1) h[((cy + y + N) % N) * N + (cx + x + N) % N] += a * (1 - d * d); } };
  for (let i = 0; i < 1500; i++) { const r = 1.2 + rnd() * rnd() * 7; mancha(rnd() * N | 0, rnd() * N | 0, r, (rnd() > .35 ? 1 : -1) * r * .16); }
  for (let i = 0; i < h.length; i++) h[i] += rnd() * .22;
  const d = new Uint8Array(N * N * 4), q = v => clamp(v * 62 + 128, 0, 255);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const i = y * N + x; d[i * 4] = q(h[y * N + (x + 1) % N] - h[y * N + (x + N - 1) % N]); d[i * 4 + 1] = q(h[((y + 1) % N) * N + x] - h[((y + N - 1) % N) * N + x]); d[i * 4 + 2] = clamp(h[i] * 40 + 128, 0, 255); d[i * 4 + 3] = 255;
  }
  const t = new T.DataTexture(d, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}

export function criarCena(canvas) {
  const r = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.02; r.localClippingEnabled = true;
  r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap;
  const FUNDO = new T.Color('#0d0b09'), cena = new T.Scene(); cena.background = FUNDO; cena.fog = new T.Fog(FUNDO, 9, 42);
  const cam = new T.PerspectiveCamera(32, 1, .05, 300);

  /* reflexo de estúdio nas cores do site: cartão dourado, cartão azul e uma faixa de luz */
  {
    const e = new T.Scene(); e.background = new T.Color('#0b0a08');
    const cartao = (cor, i, w, h, p) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(cor).multiplyScalar(i), side: T.DoubleSide })); m.position.set(...p); m.lookAt(0, 0, 0); e.add(m); };
    cartao('#fff0d8', 9, 5, 3, [-5, 4, 3]); cartao('#d9a441', 3, 8, 2, [4, 1.4, 5]); cartao('#6fa8dc', 1.5, 4, 3, [6, 1.6, -4]); cartao('#fff0d8', 1.6, 7, 7, [1, 7, 0]); cartao('#6a6152', .9, 30, 30, [0, -4, 0]);
    const g = new T.PMREMGenerator(r); cena.environment = g.fromScene(e, .03).texture; g.dispose();
  }
  const sol = new T.DirectionalLight('#ffeed6', 4.6); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048);
  Object.assign(sol.shadow.camera, { left: -2.2, right: 2.2, top: 2.2, bottom: -2.2, near: .5, far: 14 }); sol.shadow.bias = -.0004; sol.shadow.normalBias = .012;
  cena.add(sol, sol.target, new T.HemisphereLight('#8fa9c9', '#4a3f30', .22));

  /* solo */
  const u = { uGrao: { value: texturaGrao() }, uFrente: { value: 0 }, uIni: { value: -2.4 } };
  const matSolo = new T.MeshStandardMaterial({ color: '#8f8676', roughness: 1, metalness: 0, envMapIntensity: .12 });
  matSolo.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMundo;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMundo=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vMundo; uniform sampler2D uGrao; uniform float uFrente,uIni;
      float gRut; vec2 gGrad;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      { vec2 p=vMundo.xz; vec3 a=texture2D(uGrao,p*1.9).xyz-.5, b=texture2D(uGrao,p*.47+.3).xyz-.5, c=texture2D(uGrao,p*.09).xyz-.5;
        float d=abs(p.x)-.34, L=.036; float ok=smoothstep(uIni,uIni+.5,p.y)*(1.-smoothstep(uFrente-.02,uFrente+.01,p.y));
        gRut=(1.-smoothstep(L-.004,L+.006,abs(d)))*ok;
        float borda=exp(-pow((abs(d)-L-.012)/.009,2.))*ok;
        float garra=sin(p.y*6.2831/.0445);
        gGrad=a.xy*(1.25-gRut)+b.xy*.95+vec2(0.,cos(p.y*6.2831/.0445)*.42)*gRut+vec2(sign(d*p.x)*sign(d)*(-.55)*borda,0.);
        diffuseColor.rgb*=1.+a.z*.5+b.z*.4+c.z*.35; diffuseColor.rgb*=1.-gRut*(.34-.1*garra)+borda*.12; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      normal=normalize(normal-(viewMatrix*vec4(gGrad.x,0.,gGrad.y,0.)).xyz*.85);`);
  };
  const eixoLongo = t => Math.sign(t - .5) * Math.pow(Math.abs(t * 2 - 1), 2.4) * .5 + .5;
  const perto = new T.Mesh(malhaTerreno(faixa(-7, 7, 190, t => Math.sign(t - .5) * Math.pow(Math.abs(t * 2 - 1), 1.5) * .5 + .5), faixa(-6, 22, 620)), matSolo);
  const longe = new T.Mesh(malhaTerreno(faixa(-70, 70, 150, eixoLongo), faixa(-60, 72, 150, eixoLongo), true), matSolo);
  perto.receiveShadow = true; cena.add(perto, longe);

  /* pedras */
  {
    const g = new T.SphereGeometry(1, 28, 18), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const v = new T.Vector3().fromBufferAttribute(p, i), k = .8 + .3 * (ruido(v.x * 1.7 + 4, v.y * 1.7 + v.z * 2.3) * .5 + .5) + .07 * ruido(v.x * 5 + v.y * 3, v.z * 5 - v.y * 2); p.setXYZ(i, v.x * k, v.y * k * .72, v.z * k); }
    g.computeVertexNormals();
    const N = 240, m = new T.InstancedMesh(g, new T.MeshStandardMaterial({ color: '#7d7466', roughness: .96, envMapIntensity: .15 }), N), o = new T.Object3D();
    for (let i = 0; i < N; i++) {
      let x = (hash(i, 11) - .5) * 11; if (Math.abs(x) < .6) x += Math.sign(x || 1) * .62;
      const z = hash(i, 12) * 26 - 5, s = .012 + Math.pow(hash(i, 13), 5) * .13;
      o.position.set(x, altura(x, z) + s * .15, z); o.rotation.set(hash(i, 14) * 6, hash(i, 15) * 6, 0); o.scale.setScalar(s); o.updateMatrix(); m.setMatrixAt(i, o.matrix);
    }
    m.castShadow = m.receiveShadow = true; m.frustumCulled = false; cena.add(m);
  }

  /* céu: estrelas e a Terra */
  {
    const n = 900, p = new Float32Array(n * 3), c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { const a = hash(i, 21) * 6.283, e = Math.asin(hash(i, 22)), b = .25 + Math.pow(hash(i, 23), 4) * .75; p.set([Math.cos(a) * Math.cos(e) * 180, Math.sin(e) * 180, Math.sin(a) * Math.cos(e) * 180], i * 3); c.set([b, b * .96, b * .9], i * 3); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('color', new T.BufferAttribute(c, 3));
    cena.add(new T.Points(g, new T.PointsMaterial({ size: 1.7, sizeAttenuation: false, vertexColors: true, fog: false, transparent: true, opacity: .85 })));
  }
  const terra = new T.Mesh(new T.SphereGeometry(1, 48, 32), new T.ShaderMaterial({
    uniforms: { uSol: { value: new T.Vector3() }, uGrao: u.uGrao }, vertexShader: 'varying vec3 n,q;void main(){n=normalize(mat3(modelMatrix)*normal);q=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 n,q;uniform vec3 uSol;uniform sampler2D uGrao;
      float f(vec3 p){vec2 a=vec2(atan(p.x,p.z)*.16,p.y*.32);return texture2D(uGrao,a*.32,3.).b*.55+texture2D(uGrao,a*.9+.2,2.).b*.3+texture2D(uGrao,a*2.6,1.).b*.15;}
      void main(){vec3 p=normalize(q);float t=smoothstep(.5,.56,f(p*1.3)),c=smoothstep(.5,.62,f(vec3(p.x+p.y*.5,p.y*2.1,p.z)));
      vec3 k=mix(vec3(.05,.17,.38),vec3(.3,.27,.16),t*.75);k=mix(k,vec3(.92),c*.8);float l=smoothstep(-.12,.7,dot(normalize(n),uSol));
      vec3 v=normalize(cameraPosition);k=k*l*1.25+vec3(.2,.45,.85)*pow(1.-abs(normalize(mat3(viewMatrix)*n).z),3.)*l*.9;gl_FragColor=vec4(k,1.);
      #include <colorspace_fragment>
      }` }));
  terra.scale.setScalar(6.2); cena.add(terra);

  /* rover */
  const dec = (s, C) => { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return new C(a.buffer); };
  const COR = { foil: ['#e2a53c', 1, .36], silver_metal: ['#b9b4aa', .92, .34], black: ['#15151a', .5, .38], solar_001: ['#1b2f52', .55, .2], Material_002: ['#6a8f86', .3, .5], red_sensor: ['#c2492d', .2, .4] };
  const corte = new T.Plane(new T.Vector3(0, 0, -1), 99), corteLinha = new T.Plane(new T.Vector3(0, 0, 1), -99);
  const geos = {};
  function peca(nome, piv) {
    return geos[nome] ||= MALHA[nome].map(q => {
      const i16 = dec(q.p, Int16Array), i8 = dec(q.n, Int8Array), p = new Float32Array(i16.length), n = new Float32Array(i8.length);
      for (let i = 0; i < p.length; i++) { p[i] = i16[i] * .8 / 32767 - piv[i % 3]; n[i] = i8[i] / 127; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(n, 3)); g.setIndex(new T.BufferAttribute(dec(q.i, Uint16Array), 1));
      return { g, m: q.m, e: new T.EdgesGeometry(g, 32) };
    });
  }
  function montar(fantasma) {
    const linha = new T.LineBasicMaterial({ color: '#8fc1ee', transparent: true, opacity: fantasma ? 0 : .8, clippingPlanes: fantasma ? [] : [corteLinha] });
    const luz = { corpo: [], rocker: [], roda: [] };
    const veste = (grupo, nome, piv, papel) => {
      for (const q of peca(nome, piv)) {
        if (!fantasma) {
          const [c, me, ro] = COR[q.m], m = new T.MeshStandardMaterial({ color: c, metalness: me, roughness: ro, emissive: '#d9a441', emissiveIntensity: 0, side: T.DoubleSide, clippingPlanes: [corte], clipShadows: true, envMapIntensity: 1.15 });
          if (q.m === 'foil') m.onBeforeCompile = s => { // manta térmica amassada
            s.uniforms.uGrao = u.uGrao; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=position;');
            s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;uniform sampler2D uGrao;').replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{vec2 q=vec2(vP.z+vP.x*.7,vP.y*1.6+vP.x*.4)*1.5;vec2 a=texture2D(uGrao,q).xy-.5,b=texture2D(uGrao,q*2.3+.4).xy-.5;normal=normalize(normal+vec3(a*.75+b*.4,0.));}');
          };
          const o = new T.Mesh(q.g, m); o.castShadow = o.receiveShadow = true; grupo.add(o); luz[papel].push(m);
        }
        grupo.add(new T.LineSegments(q.e, linha));
      }
      return grupo;
    };
    const chassi = veste(new T.Group(), 'corpo', [0, 0, 0], 'corpo'), lados = [];
    for (const s of [0, 1]) {
      const m = s ? -1 : 1, pr = [PR[0] * m, PR[1], PR[2]], pb = [PB[0] * m, PB[1], PB[2]];
      const rk = veste(new T.Group(), 'rocker' + s, pr, 'rocker'), bg = veste(new T.Group(), 'bogie' + s, pb, 'rocker');
      rk.position.set(...pr); bg.position.set(pb[0] - pr[0], pb[1] - pr[1], pb[2] - pr[2]);
      const rodas = PASSO.z.map((z, k) => {
        const w = veste(new T.Group(), s ? 'roda3' : 'roda0', [PASSO.x * m, PASSO.y, PASSO.z[0]], 'roda'), b = k ? pb : pr;
        w.position.set(PASSO.x * m - b[0], PASSO.y - b[1], z - b[2]); (k ? bg : rk).add(w); return w;
      });
      rk.add(bg); chassi.add(rk); lados.push({ m, rk, bg, rodas, x0: [rk.position.x, bg.position.x, rodas.map(w => w.position.x)] });
    }
    cena.add(chassi); return { chassi, lados, linha, luz };
  }
  const rover = montar(false), fantasma = montar(true);

  /* eixos das juntas, visíveis na vista explodida */
  const eixos = new T.Group(), matEixo = new T.LineBasicMaterial({ color: '#8fc1ee', transparent: true, opacity: 0 }), matAnel = new T.MeshBasicMaterial({ color: '#8fc1ee', transparent: true, opacity: 0 });
  for (const m of [1, -1]) for (const [y, z] of [[PR[1], PR[2]], [PB[1], PB[2]], ...PASSO.z.map(z => [PASSO.y, z])]) {
    eixos.add(new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(.12 * m, y, z), new T.Vector3(.92 * m, y, z)]), matEixo));
    const a = new T.Mesh(new T.TorusGeometry(.021, .0032, 8, 28), matAnel); a.rotation.y = Math.PI / 2; a.position.set(.92 * m, y, z); eixos.add(a);
  }
  rover.chassi.add(eixos);

  function pose(R, x, z, exp) {
    const lado = R.lados.map(({ m }) => {
      const h = PASSO.z.map(dz => altura(x + PASSO.x * m, z + dz) + PASSO.roda);
      const tb = (h[1] - h[2]) / (PASSO.z[1] - PASSO.z[2]), hb = h[2] + tb * (PB[2] - PASSO.z[2]) + (PB[1] - PASSO.y);
      const tr = (h[0] - PASSO.y - (hb - PB[1])) / (PASSO.z[0] - PB[2]), hr = hb + tr * (PR[2] - PB[2]) + (PR[1] - PB[1]);
      return { b: Math.atan(tb), r: Math.atan(tr), y: hr };
    });
    const arf = (lado[0].r + lado[1].r) / 2, rol = Math.atan2(lado[0].y - lado[1].y, PR[0] * 2);
    R.chassi.position.set(x, (lado[0].y + lado[1].y) / 2 - PR[1] + exp * .2, z); R.chassi.rotation.set(-arf, 0, rol, 'ZXY');
    R.lados.forEach((L, i) => {
      L.rk.rotation.x = -(lado[i].r - arf); L.bg.rotation.x = -(lado[i].b - lado[i].r);
      L.rk.position.x = L.x0[0] + exp * .17 * L.m; L.bg.position.x = L.x0[1] + exp * .1 * L.m;
      L.rodas.forEach((w, k) => { w.position.x = L.x0[2][k] + exp * (k ? .13 : .23) * L.m; w.rotation.x = z / PASSO.roda; });
    });
    return R.chassi.position.y;
  }

  /* paradas: câmera e efeito. pos/alvo relativos ao rover; dx = deslocamento lateral do quadro */
  const V = (p, a, o = {}) => ({ p, a, fov: 30, exp: 0, roda: 0, rocker: 0, corpo: 0, fio: 0, dupla: 0, ...o });
  const PARADAS = {
    inicio: V([-1.75, .42, 2.05], [0, .16, 0]),
    notas: V([-2.5, .95, 1.1], [0, .1, 0]),
    multicorpo: V([-2.1, 1.5, 2.3], [0, .16, 0], { exp: 1, fov: 34 }),
    powertrain: V([-1.05, .03, .82], [-.3, -.1, .2], { roda: 1, fov: 28 }),
    suspensao: V([-2.3, .1, .05], [0, -.01, 0], { rocker: 1, fov: 25 }),
    api: V([-1.7, .75, -1.9], [0, .16, 0], { fio: 1 }),
    solo: V([-1.15, .5, -2.35], [0, .02, .1], { fov: 34 }),
    validacao: V([-2.2, .95, 2.3], [.42, .1, 0], { dupla: 1, fov: 34 }),
    sprints: V([-1.0, 1.55, 3.3], [0, -.35, -1.6], { fov: 40 }),
    fim: V([-1.5, .3, -2.9], [.2, -.12, .6], { fov: 44 }),
    doc: V([-1.75, .3, 2.0], [0, .03, 0], { fov: 33 }),
    sprint: V([-2.7, .55, -1.0], [0, .02, 0], { fov: 31 }),
    indice: V([-1.8, 1.0, 2.1], [0, .03, 0], { fov: 35 }),
  };
  const CH = ['fov', 'exp', 'roda', 'rocker', 'corpo', 'fio', 'dupla'];
  const est = { z: -1.6, p: [...PARADAS.inicio.p], a: [...PARADAS.inicio.a], ...Object.fromEntries(CH.map(c => [c, PARADAS.inicio[c]])), mx: 0, my: 0 };
  let alvo = structuredClone(est); alvo.z = 0;
  let larg = 0, alt = 0, sujo = true, vivo = true, ant = 0, estreito = false, quadro = 0;

  function medir() {
    larg = canvas.clientWidth; alt = canvas.clientHeight; if (!larg || !alt) return;
    estreito = larg < 900;
    // Teto de 1,3 Mpx: acima disso a GPU integrada engasga em 1920 × 1080.
    r.setPixelRatio(Math.min(devicePixelRatio || 1, 1.6, Math.sqrt(1.3e6 / (larg * alt)))); r.setSize(larg, alt, false);
    cam.aspect = larg / alt;
    if (estreito) cam.setViewOffset(larg, alt, 0, alt * .2, larg, alt); else cam.setViewOffset(larg, alt, -larg * .225, alt * .015, larg, alt);
    sujo = true;
  }
  const dSol = new T.Vector3(-3.6, 1.75, 1.1).normalize(), dTerra = new T.Vector3(.36, .17, 1).normalize();
  terra.material.uniforms.uSol.value.copy(new T.Vector3(-.75, .45, -.35).normalize());

  function desenhar() {
    const y = pose(rover, 0, est.z, est.exp);
    if (est.dupla > .01) pose(fantasma, 1.0, est.z, 0);
    fantasma.chassi.visible = est.dupla > .01; fantasma.linha.opacity = est.dupla * .75;
    matEixo.opacity = est.exp * .7; matAnel.opacity = est.exp; eixos.visible = est.exp > .01;
    const varre = est.z + .62 - est.fio * 1.24; corte.constant = varre; corteLinha.constant = -varre;
    for (const k of ['roda', 'rocker', 'corpo']) for (const m of rover.luz[k]) m.emissiveIntensity = est[k] * .3;
    u.uFrente.value = est.z + PASSO.z[0];
    const base = y - est.exp * .2, f = estreito ? 1.9 : clamp(1.95 / cam.aspect, 1.12, 1.5);
    cam.position.set((est.p[0] + est.mx * .16) * f, base + est.p[1] * f + est.my * .07, est.z + est.p[2] * f);
    cam.position.y = Math.max(cam.position.y, altura(cam.position.x, cam.position.z) + .07);
    cam.lookAt(est.a[0], base + est.a[1], est.z + est.a[2]); cam.fov = est.fov; cam.updateProjectionMatrix();
    sol.target.position.set(0, base, est.z); sol.position.copy(sol.target.position).addScaledVector(dSol, 7);
    terra.position.copy(cam.position).addScaledVector(dTerra, 130);
    r.render(cena, cam);
  }
  function laco(t) {
    quadro = 0; if (!vivo) return;
    const dt = Math.min(.05, (t - ant) / 1000 || .016); ant = t;
    const k = 1 - Math.exp(-dt * 4.2); let d = 0;
    const vai = (o, c, q) => { const e = q - o[c]; d = Math.max(d, Math.abs(e)); o[c] += e * k; };
    vai(est, 'z', alvo.z); for (const c of [...CH, 'mx', 'my']) vai(est, c, alvo[c]);
    for (let i = 0; i < 3; i++) { vai(est.p, i, alvo.p[i]); vai(est.a, i, alvo.a[i]); }
    if (d > .0006 || sujo) { sujo = false; desenhar(); pedir(); }
  }
  function pedir() { if (!quadro && vivo) quadro = requestAnimationFrame(laco); }
  const obs = new ResizeObserver(() => { medir(); pedir(); }); obs.observe(canvas);
  medir();
  const api = {
    // mistura de duas paradas (t de 0 a 1) e posição ao longo do caminho
    ir(a, b, t, z) {
      const A = PARADAS[a], B = PARADAS[b] || A, s = suave(clamp(t));
      alvo.p = A.p.map((v, i) => lerp(v, B.p[i], s)); alvo.a = A.a.map((v, i) => lerp(v, B.a[i], s)); for (const c of CH) alvo[c] = lerp(A[c], B[c], s);
      alvo.z = z; if (!quadro) ant = performance.now(); pedir();
    },
    rato(x, y) { alvo.mx = x; alvo.my = y; if (!quadro) ant = performance.now(); pedir(); },
    saltar() { Object.assign(est, structuredClone(alvo)); sujo = true; desenhar(); },
    ligar(v) { if (v === vivo) return; vivo = v; if (v) { ant = performance.now(); sujo = true; pedir(); } },
    destruir() { vivo = false; cancelAnimationFrame(quadro); obs.disconnect(); r.dispose(); },
  };
  return api;
}
