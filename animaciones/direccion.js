/* DIRECCION: camara, luz, primer termino, cambios de escena y los recursos que no son teatro (toma, grafico, comparacion).
   Cada tabla de este archivo es una capacidad real: capacidades.py las lee de aqui y el director solo puede pedir lo que esta. */

/* ---------- Como se mueve la camara durante una frase. q: avance 0-1 de la frase; c: [x, y, acercamiento] del plano ---------- */
const CAMARA = {
  quieta: (c) => c,
  acerca: (c, q) => [c[0], c[1], c[2] * mez(1, 1.28, suave(q))],
  aleja: (c, q) => [c[0], c[1], c[2] * mez(1.6, 1, suave(q))],
  sube: (c, q) => [c[0], c[1] + 260 / c[2] * (1 - suave(q)), c[2] * 1.06],
  baja: (c, q) => [c[0], c[1] - 260 / c[2] * (1 - suave(q)), c[2] * 1.06],
  recorre: (c, q, t, de) => de ? c.map((v, i) => mez(de[i], v, suave(q))) : c,
  sacude: (c, q, t, de, golpe) => { const k = Math.exp(-5 * Math.max(0, t - golpe)) * (t >= golpe ? 1 : 0); return [c[0] + Math.sin(t * 71) * 26 * k, c[1] + Math.cos(t * 83) * 20 * k, c[2] * (1 + .04 * k)]; }
};

/* ---------- Luz del acto. Se pinta encima; foco sigue a lo que mira la camara ---------- */
const velo = (modo, estilo) => { g.save(); g.globalCompositeOperation = modo; g.fillStyle = estilo; g.fillRect(0, 0, 1080, 1920); g.restore(); };
const aro = (x, y, r0, r1, a, b) => { const z = g.createRadialGradient(x, y, r0, x, y, r1); z.addColorStop(0, a); z.addColorStop(1, b); return z; };
const LUZ = {
  natural: () => {},
  foco: (x, y) => { velo('multiply', aro(x, y, 170, 760, '#ffffff', '#232838')); velo('screen', aro(x, y - 60, 0, 520, '#FFE7B033', '#00000000')); },
  contraluz: (x, y) => { velo('multiply', '#6B5A63'); velo('screen', aro(x, 1080, 0, 900, '#FFC27A', '#00000000')); },
  tenue: () => velo('multiply', aro(540, 1000, 200, 1200, '#A9B2C9', '#39425C')),
  calida: () => velo('soft-light', '#FFB257AA'),
  fria: () => velo('soft-light', '#4F86C6BB'),
  ventana: () => { g.save(); g.globalCompositeOperation = 'screen'; for (const d of [0, 300]) { const z = g.createLinearGradient(1080, 500, 200, 1500); z.addColorStop(0, '#FFE9B855'); z.addColorStop(1, '#FFE9B800'); g.fillStyle = z; g.beginPath(); g.moveTo(1130, 420 + d * .5); g.lineTo(1130, 620 + d * .5); g.lineTo(260 + d, 1640); g.lineTo(20 + d, 1640); g.fill(); } g.restore(); velo('multiply', '#D8D2DC'); }
};

/* ---------- Primer termino: algo cerca de la camara, oscuro y desenfocado. Da profundidad y llena el borde de abajo ---------- */
const FRENTE = {
  hojas: () => { for (let i = 0; i < 12; i++) { const iz = i % 2, x = iz ? -70 + i * 7 : 1150 - i * 7, y = 1990 - i * 34, a = (iz ? -1.05 : -2.1) + (ruido(i) - .5) * .8; for (const k of [.35, .6, .85]) ovalo(x + Math.cos(a) * 430 * k, y + Math.sin(a) * 430 * k, 92 * (1.15 - k), 60 * (1.15 - k), { f: i % 3 ? '#1E3328' : '#2A4433', l: null }); linea([[x, y], [x + Math.cos(a) * 420, y + Math.sin(a) * 420]], '#1E3328', 16, false); } },
  multitud: () => { for (let i = 0; i < 9; i++) { const x = -40 + i * 145, y = 1960 + ruido(i) * 60; ovalo(x, y - 190, 66, 74, { f: '#1D1F28', l: null }); ovalo(x, y + 20, 124, 150, { f: '#1D1F28', l: null }); } },
  rocas: () => { forma([[-200, 2050], [-200, 1660], [20, 1620], [150, 1740], [330, 1810], [480, 2050]], { f: '#2B2A2E', l: null }); forma([[1280, 2050], [1280, 1600], [1040, 1640], [930, 1780], [720, 1830], [620, 2050]], { f: '#242328', l: null }); },
  telon: () => { for (const s of [0, 1]) con(s ? 1080 : 0, 0, 0, [s ? -1 : 1, 1], () => { for (let i = 0; i < 3; i++) forma([[-60 + i * 52, -60], [40 + i * 52, -60], [24 + i * 44, 1980], [-60 + i * 44, 1980]], { f: i % 2 ? '#5E1F22' : '#74282A', l: null }); }); },
  niebla: null, particulas: null   // se dibujan en vivo
};
const _frente = {};
function primerTermino(n, cx, t) {
  if (n === 'niebla') return alfa(.3, () => { for (let i = 0; i < 6; i++) { const x = ((i * 420 + t * (26 + i * 5)) % 2000) - 460; g.fillStyle = aro(x, 1560 + i * 50, 0, 430, '#EDE6D6', '#EDE6D600'); g.fillRect(x - 430, 1130 + i * 50, 860, 860); } });
  if (n === 'particulas') return particulas(34, (i, r, c) => alfa(.5 * Math.sin(Math.PI * c), () => { g.fillStyle = '#FFE9B8'; g.beginPath(); g.arc(r * 1200 - 60 + on(t + i, .1, 40), 1900 - c * 1300, 2.5 + ruido(i) * 4, 0, 7); g.fill(); }), .09);
  if (!FRENTE[n]) return;
  if (!_frente[n]) { const c = Object.assign(document.createElement('canvas'), { width: 1480, height: 2000 }), G = g, t0 = T; g = c.getContext('2d'); T = 0; g.filter = 'blur(9px)'; g.translate(200, 0); FRENTE[n](); g = G; T = t0; _frente[n] = c; }
  g.drawImage(_frente[n], -200 - (cx - 540) * .55 + on(t, .08, 9), 0);
}

/* ---------- Paso de un acto al siguiente. p: 0-1; a(), b(): dibujan el que sale y el que entra ---------- */
const _en = (s, o, fn) => { g.save(); g.globalAlpha = o; g.translate(540, 1000); g.scale(s, s); g.translate(-540, -1000); fn(); g.restore(); };
let LIENZO_T; const aparte = fn => { LIENZO_T = LIENZO_T || Object.assign(document.createElement('canvas'), { width: 1080, height: 1920 }); const G = g; g = LIENZO_T.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, 1080, 1920); fn(); g = G; return LIENZO_T; };
const PASO = {
  corte: { d: .02, f: (p, a, b) => b() },
  fundido: { d: .6, f: (p, a, b) => { a(); const c = aparte(b); g.globalAlpha = suave(p); g.drawImage(c, 0, 0); g.globalAlpha = 1; } },
  barrido: { d: .6, f: (p, a, b) => { const e = suave(p); g.save(); g.translate(-1080 * e, 0); g.beginPath(); g.rect(0, 0, 1080, 1920); g.clip(); a(); g.restore(); g.save(); g.translate(1080 * (1 - e), 0); g.beginPath(); g.rect(0, 0, 1080, 1920); g.clip(); b(); g.restore(); } },
  circulo: { d: .65, f: (p, a, b) => { a(); g.save(); g.beginPath(); g.arc(540, 1050, 1250 * suave(p), 0, 7); g.clip(); b(); g.restore(); } },
  acercar: { d: .7, f: (p, a, b) => { const e = p * p; _en(1 + 1.6 * e, 1, a); const c = aparte(b), k = lim((p - .35) / .65); g.save(); g.globalAlpha = suave(k); g.translate(540, 1000); g.scale(mez(.72, 1, suave(k)), mez(.72, 1, suave(k))); g.translate(-540, -1000); g.drawImage(c, 0, 0); g.restore(); } },
  subir: { d: .65, f: (p, a, b) => { const e = suave(p); g.save(); g.translate(0, 1920 * e); g.beginPath(); g.rect(0, 0, 1080, 1920); g.clip(); a(); g.restore(); g.save(); g.translate(0, -1920 * (1 - e)); g.beginPath(); g.rect(0, 0, 1080, 1920); g.clip(); b(); g.restore(); } },
  destello: { d: .5, f: (p, a, b) => { p < .4 ? a() : b(); g.fillStyle = `rgba(255,248,230,${p < .4 ? p / .4 : 1 - (p - .4) / .6})`; g.fillRect(0, 0, 1080, 1920); } }
};

/* ---------- Recursos que ocupan toda la pantalla ---------- */
const RECURSO = {
  teatro: null,   // lugares, objetos y personas: cuento.js
  toma(a, t) {
    const ini = a.ini, k = a.k || [], n = a.toma, f = OBJ[n]; degradado([A.cielo[0], A.cielo[1]]);
    const o = { t: t - ini, dur: Math.min(a.fin, 999 + ini) - ini, k: k.map(x => x - ini), noche: a.hora === 'noche', paso: (i, d = .9) => k[i] === undefined ? 0 : suave((t - k[i]) / d), golpe: (i, d = .5) => k[i] === undefined ? 0 : t < k[i] ? 0 : rebota((t - k[i]) / d), tramo: i => k[i] === undefined ? 0 : lim((t - k[i]) / Math.max(.3, (k[i + 1] ?? Math.min(a.fin, k[i] + 4)) - k[i])) };
    if (!f) { avisar(`toma ${n}: no se dibujó`); return; } g.save(); try { f.d(o); } catch (x) { avisar(`toma ${n}: ${x.message}`); } g.restore();
  },
  grafico(a, t) {
    const q = a.grafico || {}, f = GRAFICO[q.tipo]; if (a.lugar && a.lugar !== 'estudio') { for (const [k, d] of (LUGAR[a.lugar] || LUGAR.estudio)()) if (k !== 'frente') d(); velo('multiply', A === HORAS.noche ? '#59617A' : '#E9DFCB'); alfa(.8, () => { g.fillStyle = A.cielo[0]; g.fillRect(40, 600, 1000, 800); }); } else LUGAR.estudio().forEach(([, d]) => d());
    if (!f) return avisar('gráfico desconocido: ' + q.tipo);
    const K = a.avances || []; let p = K.length ? 0 : lim((t - a.ini - .2) / 2.2); for (const z of K) if (t >= z.t) p = mez(p, z.v, suave((t - z.t) / z.d));
    try { f({ t: t - a.ini, p, datos: datosDe(q) }); } catch (x) { avisar(`gráfico ${q.tipo}: ${x.message}`); }
  },
  comparacion(a, t) {
    /* Si el segundo lado entra despues, el primero ocupa toda la pantalla y se corre a la izquierda cuando el segundo llega */
    const [s1, s2] = a.sub, v2 = s2 && s2.desde !== undefined ? suave((t - s2.desde) / .7) : 1, ancho = [1080 - 540 * v2, 540 * v2], x0 = [0, 1080 - 540 * v2], dx = [-270 * v2, 270 + 540 * (1 - v2)];
    [s1, s2].forEach((s, i) => { if (!s || ancho[i] < 2) return; g.save(); g.beginPath(); g.rect(x0[i], 0, ancho[i], 1920); g.clip(); g.translate(dx[i], 0); dibujaActo(s, t); g.restore();
      if (s.nombre) alfa(i ? v2 : 1, () => { const x = x0[i] + ancho[i] / 2, b = s.pais ? 58 : 0; caja4(x - 225, 1392, 450, 92, { f: '#F4EAD5', l: '#2A2320', w: 5 }); if (b) con(x - 205, 1410, 0, 1, () => bandera(s.pais, 84, 56)); letrero(s.nombre, x + b * .8, 1440, { t: 56, color: '#2A2320', ancho: 400 - b * 1.7 }); }); });
    if (v2 > 0) alfa(v2, () => linea([[1080 - 540 * v2, -20], [1080 - 540 * v2, 1940]], '#F4EAD5', 12, false));
  }
};
/* El interes lo calcula el programa, no la IA: asi la cuenta siempre esta bien */
function datosDe(q) {
  const i = (q.datos || {}).interes; if (!i || q.tipo !== 'curva') return q.datos; const n = Math.max(1, Math.min(60, +i.anios || 10)), r = (+i.tasa || 10) / 100, c = +i.capital || 100, L = [...Array(n + 1)].map((_, k) => k);
  return { unidad: q.datos.unidad || 'soles', x: ['hoy', `${n} años`], resalta: 0, series: [{ nombre: i.nombre || 'Compuesto', color: 'rojo', v: L.map(k => c * (1 + r) ** k) }, { nombre: i.nombre2 || 'Simple', color: 'celeste', v: L.map(k => c * (1 + r * k)) }] };
}
/* Camara de una toma o un grafico: a = [x, y] de 0 a 100 en la pantalla */
function planoLibre(a, e, t) {
  const pon = v => Array.isArray(v) ? [v[0] * 10.8, v[1] * 19.2] : null, c = e.camara || {}, s = pon(c.a) ? lim(c.zoom || 1, 1, 3) : 1, x = pon(c.a) || [540, 960], de = pon(c.desde); const q = lim((t - e.ini) / (e.fin - e.ini));
  return (CAMARA[c.mueve] || CAMARA.quieta)([...x, s], q, t, de && [...de, s], e.golpe ?? e.ini);
}
