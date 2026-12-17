/* PERSONAJES: titeres de papel con huesos. Todo depende del segundo t, asi que cualquier instante se puede dibujar solo.
   Agregar un gesto = agregar una funcion a POSES. Agregar ropa o sombrero = agregar una rama a vestir() o sombrero(). */
let g, T = 0, TINTA = '#F4EAD5';
const lim = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mez = (a, b, p) => a + (b - a) * p;
const suave = p => { p = lim(p); return p * p * (3 - 2 * p); }, rebota = p => { p = lim(p); return 1 + 2.3 * (p - 1) ** 3 + 1.3 * (p - 1) ** 2; };
const ruido = n => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };
const tono = (c, k) => { const n = parseInt(c.slice(1), 16), f = v => Math.round(lim(k < 0 ? v * (1 + k) : v + (255 - v) * k, 0, 255)); return `rgb(${f(n >> 16)},${f(n >> 8 & 255)},${f(n & 255)})`; };

/* Trazo a mano: los puntos tiemblan un poco unas 6 veces por segundo, como dibujos animados en papel */
function camino(pts, cerrado, curva, tiembla = 1.5) {
  const b = Math.floor(T * 6) % 5, P = pts.map(([x, y], i) => [x + (ruido(i * 3.1 + pts.length + b * 17) - .5) * 2 * tiembla, y + (ruido(i * 5.3 + pts.length + b * 29) - .5) * 2 * tiembla]), n = P.length;
  g.beginPath(); g.moveTo(...P[0]);
  for (let i = 0; i < n - (cerrado ? 0 : 1); i++) {
    const q = j => cerrado ? P[(j + n) % n] : P[lim(j, 0, n - 1)], [a, c, d, e] = [q(i - 1), q(i), q(i + 1), q(i + 2)];
    curva ? g.bezierCurveTo(c[0] + (d[0] - a[0]) / 6, c[1] + (d[1] - a[1]) / 6, d[0] - (e[0] - c[0]) / 6, d[1] - (e[1] - c[1]) / 6, ...d) : g.lineTo(...d);
  }
  if (cerrado) g.closePath();
}
/* forma(puntos, {f: relleno, l: linea (null = sin linea), w: grosor, c: curva}) */
function forma(pts, { f, l = TINTA, w = 5, c = false, abierta = false, j = 1.5 } = {}) {
  g.lineJoin = g.lineCap = 'round'; camino(pts, !abierta, c, j); if (f) { g.fillStyle = f; g.fill(); } if (l) { g.strokeStyle = l; g.lineWidth = w; g.stroke(); }
}
const linea = (pts, l = TINTA, w = 5, c = true) => forma(pts, { l, w, c, abierta: true });
const ovalo = (x, y, a, b = a, o = {}) => forma([...Array(12)].map((_, i) => [x + Math.cos(i * Math.PI / 6) * a, y + Math.sin(i * Math.PI / 6) * b]), { c: true, j: Math.min(1.5, Math.min(a, b) * .07), ...o });
const caja4 = (x, y, w, h, o = {}) => forma([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], o);
const con = (x, y, r, s, fn) => { g.save(); g.translate(x, y); if (r) g.rotate(r); if (s !== 1) Array.isArray(s) ? g.scale(...s) : g.scale(s, s); fn(); g.restore(); };
function letrero(txt, x, y, { t = 60, color = TINTA, ancho = 900, fuente = "700 1px Bahnschrift,'Arial Narrow'", al = 'center', r = 0 } = {}) {
  g.save(); g.translate(x, y); g.rotate(r); g.textAlign = al; g.textBaseline = 'middle'; g.fillStyle = color; const F = s => fuente.replace('1px', s + 'px');
  g.font = F(t); const m = g.measureText(txt).width; if (m > ancho) g.font = F(t * ancho / m); g.fillText(txt, 0, 0); g.restore();
}

const PIELES = { clara: '#F0C6A0', trigue: '#D9A074', morena: '#B57B50', oscura: '#7D4F33' };
const TELAS = { rojo: '#B8392F', azul: '#35587A', marino: '#22364F', verde: '#4E7048', amarillo: '#D9A63A', marron: '#7A5236', negro: '#2B2A30', blanco: '#E9DFC9', morado: '#6C4A7E', celeste: '#6FA3B8', gris: '#77787C', rosado: '#CC7185', naranja: '#CF6E33' };
const tela = c => TELAS[c] || (/^#[0-9a-f]{6}$/i.test(c || '') ? c : TELAS.azul);

/* Cada pose: manos (izquierda = atras, derecha = adelante) medidas desde el hombro, pies desde la cadera, inclinacion, cabeza, altura */
const Q = { mi: [-22, 138], md: [26, 138], pi: [-22, 150], pd: [22, 150], inc: 0, cab: 0, baja: 0, giro: 0, boca: 0 };
const on = (t, v = 1, a = 1) => Math.sin(t * v * Math.PI * 2) * a;
const POSES = {
  quieto: t => ({ mi: [-24 + on(t, .23, 3), 136], md: [28 + on(t, .27, 3), 136], cab: on(t, .17, .03) }),
  habla: t => ({ md: [84 + on(t, .9, 14), 40 + on(t, 1.3, 20)], mi: [-40, 110 + on(t, .7, 12)], cab: on(t, .8, .06), boca: 1 }),
  saluda: t => ({ md: [66 + on(t, 1.8, 24), -112], cab: -.06, boca: .6 }),
  senala: t => ({ md: [146, -20 + on(t, .5, 4)], cab: .03, inc: .05 }),
  piensa: t => ({ md: [44, -32], mi: [34, 74], cab: .12 + on(t, .25, .03), inc: -.02 }),
  celebra: t => ({ md: [66, -128 + on(t, 2.2, 14)], mi: [-66, -128 - on(t, 2.2, 14)], baja: -Math.abs(on(t, 1.1, 26)), cab: -.1, boca: 1 }),
  triste: t => ({ mi: [-10, 142], md: [18, 142], inc: .12, cab: .34, baja: 8 }),
  sorpresa: t => ({ mi: [-78, 10], md: [84, 4], inc: -.1, cab: -.1, baja: -6, boca: 1 }),
  enojo: t => ({ mi: [-34, 60], md: [60 + on(t, 3, 3), 66], inc: .08, cab: .05 }),
  brazos: t => ({ mi: [52, 62], md: [-8, 70], cab: on(t, .2, .03), inc: -.03 }),
  trabaja: t => { const p = (t * 1.1) % 1, k = p < .6 ? suave(p / .6) : 1 - suave((p - .6) / .18); return { md: [mez(96, 46, k), mez(72, -110, k)], mi: [70, 70], inc: mez(.24, -.03, k), baja: mez(12, 0, k) }; },
  escribe: t => ({ md: [72 + on(t, 1.6, 12), 66 + on(t, 3.1, 4)], mi: [58, 80], cab: .24, inc: .08 }),
  lee: t => ({ md: [76, 40], mi: [60, 44], cab: .2 + on(t, .3, .03) }),
  levanta: t => ({ md: [40, -138], mi: [-30, 120], cab: -.12, boca: .7 }),
  ofrece: t => ({ md: [128, 48], mi: [96, 62], inc: .07 }),
  lucha: t => { const p = (t * .9) % 1, k = p < .5 ? suave(p / .5) : 1 - suave((p - .5) / .16); return { md: [mez(142, 30, k), mez(8, -118, k)], mi: [-58, 46], inc: mez(.22, -.08, k), pi: [-60, 142], pd: [58, 142], baja: 12 }; },
  rema: t => { const a = t * Math.PI * 1.3; return { md: [84 + Math.cos(a) * 40, 60 + Math.sin(a) * 22], mi: [58 + Math.cos(a) * 40, 70 + Math.sin(a) * 22], inc: .12 + Math.cos(a) * .12 }; },
  sentado: t => ({ mi: [44, 108], md: [58, 108], pi: [84, 74], pd: [98, 78], baja: 74, cab: on(t, .2, .03) }),
  rodillas: t => ({ md: [60, 70], mi: [44, 78], pi: [-70, 62], pd: [48, 66], baja: 84, inc: .1, cab: .16 }),
  abraza: t => ({ md: [108, 8], mi: [96, 40], inc: .12, cab: .12 }),
  cae: t => ({ giro: -1.45, mi: [-50, 60], md: [70, 40], pi: [-18, 148], pd: [30, 140], baja: 118, cab: -.1 }),
  nada: t => ({ giro: 1.25, md: [60 + on(t, .9, 50), -90], mi: [-40 - on(t, .9, 50), 60], pi: [-16 + on(t, 2, 16), 146], pd: [16 - on(t, 2, 16), 146], baja: 40 }),
  salta: t => { const p = lim(t / .9); return { baja: -190 * Math.sin(p * Math.PI) + (p < .12 ? 20 : 0), md: [70, -90], mi: [-70, -90], pi: [-34, 110], pd: [36, 120], boca: 1 }; },
  firme: t => ({ md: [34, -62], mi: [-20, 140], inc: -.03, cab: -.03 })
};
const PASAJERAS = { saluda: 2.4, sorpresa: 2.2, salta: .9, levanta: 3.5, ofrece: 2.6, senala: 2.8, enojo: 3 };   // despues vuelven a quieto
const CARA_DE = { celebra: 'feliz', saluda: 'feliz', triste: 'triste', sorpresa: 'sorpresa', enojo: 'enojo', lucha: 'enojo', piensa: 'pensativa', cae: 'cerrada', abraza: 'feliz', levanta: 'feliz' };
const mezclaPose = (a, b, p) => { const r = {}; for (const k in Q) { const x = a[k] ?? Q[k], y = b[k] ?? Q[k]; r[k] = Array.isArray(x) ? [mez(x[0], y[0], p), mez(x[1], y[1], p)] : mez(x, y, p); } return r; };

/* Brazo o pierna de dos huesos que llega a un punto: calcula solo donde va el codo o la rodilla */
function doblar(x, y, hx, hy, L, lado) { const d = lim(Math.hypot(hx - x, hy - y), 1, 2 * L - .5), a = Math.atan2(hy - y, hx - x), b = Math.acos(d / (2 * L)) * lado; return [[x + Math.cos(a + b) * L, y + Math.sin(a + b) * L], [x + Math.cos(a) * d, y + Math.sin(a) * d]]; }
const codo = (q, cuelga) => mez(lim(q[0] / 30, -1, 1), cuelga, suave((q[1] - 60) / 60));   // el codo cae por su peso
function miembro(x, y, pt, L, lado, color, ancho, piel) {
  const [c, m] = doblar(x, y, x + pt[0], y + pt[1], L, lado); g.lineCap = g.lineJoin = 'round';
  for (const [w, k] of [[ancho + 9, TINTA], [ancho, color]]) { camino([[x, y], c, m], false, false, .8); g.strokeStyle = k; g.lineWidth = w; g.stroke(); }
  if (piel) ovalo(m[0], m[1], 14, 14, { f: piel, w: 4 }); return m;
}

function sombrero(a, color) {
  const n = a.sombrero, s = { w: 4.5 };
  if (n === 'chullo') { forma([[-62, -8], [-54, -56], [0, -92], [54, -56], [62, -8]], { f: color, c: true, ...s }); linea([[-58, -24], [-30, -34], [0, -24], [30, -34], [58, -24]], TELAS.amarillo, 6, false); forma([[-64, -10], [-46, -8], [-52, 44]], { f: color, ...s }); forma([[64, -10], [46, -8], [52, 44]], { f: color, ...s }); linea([[-52, 44], [-54, 74]], TELAS.amarillo, 5); linea([[52, 44], [54, 74]], TELAS.amarillo, 5); ovalo(0, -96, 11, 11, { f: TELAS.amarillo, ...s }); }
  else if (n === 'sombrero') { forma([[-40, -36], [-32, -92], [0, -98], [32, -92], [40, -36]], { f: color, c: true, ...s }); ovalo(0, -36, 88, 14, { f: color, ...s }); linea([[-38, -50], [38, -50]], tono('#000000', .1), 9); }
  else if (n === 'paja') { forma([[-96, -20], [0, -96], [96, -20], [0, -8]], { f: '#D8B262', ...s }); linea([[0, -92], [-40, -18]], '#B48C40', 3); linea([[0, -92], [36, -18]], '#B48C40', 3); }
  else if (n === 'gorra') { forma([[-64, -30], [-70, -66], [0, -86], [74, -66], [62, -30]], { f: color, c: true, ...s }); forma([[-4, -34], [66, -34], [84, -20], [10, -22]], { f: '#1c1c22', ...s }); ovalo(26, -54, 9, 9, { f: TELAS.amarillo, w: 3 }); linea([[-60, -36], [62, -36]], TELAS.amarillo, 6); }
  else if (n === 'bicornio') { forma([[-98, -22], [-52, -74], [0, -98], [56, -74], [100, -22], [0, -38]], { f: '#23232B', c: true, ...s }); ovalo(6, -60, 11, 11, { f: TELAS.rojo, w: 3 }); }
  else if (n === 'quepi') { forma([[-54, -30], [-46, -86], [48, -80], [58, -30]], { f: color, ...s }); forma([[6, -32], [60, -32], [78, -18], [16, -20]], { f: '#1c1c22', ...s }); linea([[-50, -44], [54, -42]], TELAS.amarillo, 6); }
  else if (n === 'mascaypacha') { linea([[-62, -30], [0, -42], [62, -30]], TELAS.rojo, 18); for (let i = -2; i < 4; i++) linea([[i * 8, -36], [i * 8 + on(T + i, .5, 1.5), -12]], TELAS.rojo, 5); forma([[-4, -50], [-16, -108], [0, -126], [12, -104], [8, -50]], { f: '#F2E8D0', c: true, ...s }); forma([[10, -50], [18, -104], [30, -112], [30, -90], [18, -48]], { f: '#2B2A30', c: true, ...s }); }
  else if (n === 'casco') { forma([[-66, -26], [-52, -76], [0, -94], [52, -76], [66, -26]], { f: color, c: true, ...s }); linea([[-76, -24], [80, -24]], TINTA, 9); }
  else if (n === 'morrion') { forma([[-58, -30], [-44, -84], [0, -100], [44, -84], [58, -30]], { f: '#9BA1A6', c: true, ...s }); forma([[-92, -44], [0, -20], [92, -44], [0, -36]], { f: '#B4BABF', c: true, ...s }); linea([[0, -100], [0, -36]], '#70767B', 7); }
  else if (n === 'aviador') { forma([[-64, 8], [-60, -50], [0, -78], [60, -50], [60, -18], [0, -30], [-36, 0], [-44, 40]], { f: '#6B4A32', c: true, ...s }); ovalo(14, -48, 19, 14, { f: '#A9CBD0', w: 5 }); ovalo(48, -46, 14, 13, { f: '#A9CBD0', w: 5 }); }
  else if (n === 'copa') { caja4(-42, -126, 84, 94, { f: '#23232B', ...s }); ovalo(0, -34, 74, 11, { f: '#23232B', ...s }); linea([[-40, -48], [40, -48]], TELAS.rojo, 9); }
  else if (n === 'corona') forma([[-48, -38], [-56, -92], [-24, -66], [0, -104], [24, -66], [56, -92], [48, -38]], { f: TELAS.amarillo, ...s });
  else if (n === 'manto') forma([[-70, 66], [-72, -20], [0, -80], [64, -30], [40, -34], [0, -52], [-40, -20], [-40, 66]], { f: color, c: true, ...s });
  else if (n === 'boina') forma([[-60, -32], [-72, -62], [0, -84], [70, -58], [58, -32]], { f: color, c: true, ...s });
}
function cabeza(a, piel, cara, t, boca) {
  const pelo = a.pelo_color === 'canoso' ? '#D8D3C8' : a.pelo_color === 'castano' ? '#6B452B' : '#2A211F', k = a.pelo || 'corto', s = { w: 4.5 }, col = tela(a.sombrero_color || a.color);
  if (k === 'largo') forma([[-60, -20], [-74, 50], [-58, 100], [-10, 84], [40, 90], [62, 20], [50, -40]], { f: pelo, c: true, ...s });
  if (k === 'trenzas') for (const x of [-56, 44]) { linea([[x, 10], [x - 5, 60], [x, 112]], TINTA, 26); linea([[x, 10], [x - 5, 60], [x, 112]], pelo, 18); ovalo(x, 116, 8, 8, { f: TELAS.rojo, w: 3 }); }
  if (k === 'mono') ovalo(-34, -62, 26, 24, { f: pelo, ...s });
  ovalo(0, 0, 60, 63, { f: piel, w: 5.5 }); ovalo(-46, 8, 10, 14, { f: piel, w: 4 });
  if (k !== 'calvo') forma(k === 'rulos' ? [[-62, 4], [-74, -30], [-50, -66], [-14, -80], [28, -74], [62, -44], [56, -18], [26, -36], [-10, -34], [-40, -14]] : [[-60, 12], [-62, -30], [-30, -64], [16, -68], [56, -36], [54, -18], [14, -38], [-34, -26], [-46, 10]], { f: pelo, c: true, ...s });
  // cara: mira un poco hacia adelante
  const oj = '#231815', p = (t * .31 + (a.n || 0) * .37) % 1 > .965, cer = p || cara === 'cerrada' || cara === 'calma', A = cara === 'sorpresa' ? 8.5 : 6, ce = { enojo: [8, -5], triste: [-8, 5], sorpresa: [-10, -8], pensativa: [1, -9], feliz: [-4, -1] }[cara] || [0, 0];   // ceja: [lado de la nariz, lado de afuera]
  for (const [i, x] of [-8, 32].entries()) {
    cer ? linea([[x - 9, -3], [x, 2], [x + 9, -3]], oj, 4.5) : ovalo(x, -3, A * .85, A, { f: oj, l: null });
    const [z0, z1] = i ? ce : [ce[1], ce[0]]; linea([[x - 11, -22 + z0], [x + 11, -22 + z1]], pelo === '#D8D3C8' ? '#8c877d' : pelo, 5.5, false);
  }
  linea([[14, 2], [21, 15], [12, 17]], tono(rgbHex(piel), -.32), 4.5);
  const bx = 12, by = 34, ab = boca ? Math.abs(on(t, 2.7)) * boca : 0;
  if (ab > .25 || cara === 'sorpresa') ovalo(bx, by, cara === 'sorpresa' ? 9 : 13, cara === 'sorpresa' ? 12 : 4 + ab * 9, { f: '#6E2420', l: null });
  else if (cara === 'feliz' || cara === 'calma') linea([[bx - 17, by - 5], [bx, by + 6], [bx + 17, by - 6]], oj, 5);
  else if (cara === 'triste') linea([[bx - 14, by + 6], [bx, by - 3], [bx + 14, by + 6]], oj, 5);
  else linea([[bx - 13, by + 1], [bx + 12, by + (cara === 'enojo' ? 3 : 0)]], oj, 5);
  const b = a.barba; if (b === 'bigote' || b === 'barba' || b === 'patillas') if (b !== 'patillas') forma([[bx - 24, by - 8], [bx, by - 17], [bx + 24, by - 8], [bx, by - 8]], { f: pelo, l: null, c: true });
  if (b === 'barba') forma([[-46, 16], [-30, 54], [8, 82], [44, 54], [52, 22], [34, 44], [bx, 46], [-20, 38]], { f: pelo, c: true, ...s });
  if (b === 'patillas') { forma([[-50, -8], [-32, -4], [-22, 36], [0, 50], [-18, 60], [-44, 40]], { f: pelo, c: true, w: 3.5 }); forma([[54, -2], [48, 34], [26, 50], [40, 52], [56, 34]], { f: pelo, c: true, w: 3.5 }); forma([[bx - 24, by - 8], [bx, by - 17], [bx + 24, by - 8], [bx, by - 7]], { f: pelo, l: null, c: true }); }
  if (a.lentes) { ovalo(-8, -2, 16, 14, { l: oj, w: 4 }); ovalo(32, -2, 16, 14, { l: oj, w: 4 }); linea([[8, -3], [16, -3]], oj, 4); }
  sombrero(a, col);
}
const rgbHex = c => c[0] === '#' ? c : '#' + c.match(/\d+/g).map(v => (+v).toString(16).padStart(2, '0')).join('');

/* Torso segun la ropa. Origen: cadera. El hombro queda en y = -150 */
function vestir(a, c) {
  const r = a.ropa || 'camisa', osc = tono(c, -.28), cla = tono(c, .28), oro = TELAS.amarillo, s = { w: 5.5 }, piel = PIELES[a.piel] || PIELES.trigue;
  if (r === 'poncho') { forma([[-24, -164], [24, -164], [104, -40], [86, 8], [0, 26], [-86, 8], [-100, -40]], { f: c, ...s }); for (const [y, k] of [[-30, oro], [-12, TELAS.blanco], [2, osc]]) linea([[-92 + (y + 30) * .2, y - 4], [0, y + 12], [94 - (y + 30) * .2, y - 4]], k, 8); }
  else if (r === 'pollera') { forma([[-50, -50], [50, -50], [104, 92], [-104, 92]], { f: tela(a.color2 || 'rojo'), ...s }); linea([[-96, 74], [96, 74]], oro, 8, false); forma([[-52, -156], [52, -156], [52, -44], [-52, -44]], { f: TELAS.blanco, ...s }); forma([[-62, -158], [0, -96], [62, -158], [72, -70], [0, -56], [-72, -70]], { f: c, ...s }); ovalo(0, -98, 9, 9, { f: oro, w: 3 }); }
  else if (r === 'vestido' || r === 'habito') { forma([[-50, -156], [50, -156], [46, -60], [r === 'habito' ? 74 : 96, r === 'habito' ? 128 : 96], [r === 'habito' ? -74 : -96, r === 'habito' ? 128 : 96], [-46, -60]], { f: c, ...s }); linea([[-46, -60], [46, -60]], r === 'habito' ? TELAS.blanco : cla, 9, false); if (r === 'habito') forma([[-24, -156], [24, -156], [20, 118], [-20, 118]], { f: TELAS.negro, w: 3.5 }); }
  else if (r === 'tunica') { forma([[-60, -158], [60, -158], [72, 50], [-72, 50]], { f: c, ...s }); forma([[-18, -158], [0, -128], [18, -158]], { f: piel, w: 4 }); for (let i = 0; i < 6; i++) caja4(-64 + i * 21.5, -46, 21, 28, { f: [oro, TELAS.blanco, TELAS.negro][i % 3], w: 3 }); linea([[-70, 34], [70, 34]], oro, 9, false); }
  else {
    const largo = ['saco', 'uniforme', 'bata', 'casaca'].includes(r) ? 34 : 4; forma([[-56, -156], [56, -156], [52, -40], [58, largo], [-58, largo], [-52, -40]], { f: c, ...s });
    if (r === 'uniforme' || r === 'casaca') { linea([[4, -150], [4, largo - 4]], osc, 5, false); for (const y of [-126, -96, -66, -36]) { ovalo(-16, y, 5, 5, { f: oro, l: null }); ovalo(24, y, 5, 5, { f: oro, l: null }); } for (const x of [-56, 56]) { ovalo(x, -154, 24, 10, { f: oro, w: 3.5 }); for (let i = -2; i < 3; i++) linea([[x + i * 8, -148], [x + i * 8, -136]], oro, 4); } linea([[-54, -24], [54, -24]], oro, 9, false); if (a.banda) { linea([[-46, -150], [0, -84], [50, -30]], TELAS.rojo, 22, false); linea([[-46, -150], [0, -84], [50, -30]], TELAS.blanco, 8, false); } }
    else if (r === 'saco') { forma([[-20, -156], [8, -84], [32, -156]], { f: TELAS.blanco, w: 4 }); forma([[0, -150], [14, -150], [18, -104], [8, -90], [0, -104]], { f: tela(a.color2 || 'rojo'), w: 3 }); linea([[8, -84], [8, largo - 4]], osc, 5, false); if (a.banda) { linea([[-46, -150], [0, -84], [50, -30]], TELAS.rojo, 22, false); linea([[-46, -150], [0, -84], [50, -30]], TELAS.blanco, 8, false); } }
    else if (r === 'bata') { forma([[-16, -156], [6, -108], [28, -156]], { f: TELAS.celeste, w: 4 }); linea([[6, -108], [6, largo]], osc, 4, false); }
    else if (r === 'chaleco') { forma([[-18, -156], [18, -156], [14, 0], [-14, 0]], { f: TELAS.blanco, w: 3.5 }); linea([[-54, -70], [-14, -70]], '#F2E8D0', 10, false); linea([[14, -70], [54, -70]], '#F2E8D0', 10, false); }
    else if (r === 'armadura') { linea([[0, -150], [0, -10]], cla, 6, false); linea([[-50, -104], [50, -104]], osc, 5); linea([[-52, -44], [52, -44]], osc, 8, false); }
    else { forma([[-16, -157], [2, -134], [20, -157]], { f: piel, w: 4 }); linea([[-52, -6], [56, -6]], osc, 9, false); }
  }
}
/* Objeto en la mano. Origen: la mano */
function enMano(n, t) {
  const s = { w: 4 };
  if (n === 'espada') { forma([[-5, -14], [5, -14], [4, -150], [0, -168], [-4, -150]], { f: '#D5DCDD', ...s }); linea([[-20, -14], [20, -14]], TELAS.amarillo, 9, false); linea([[0, -12], [0, 14]], TELAS.marron, 10, false); }
  else if (n === 'lanza') { linea([[0, 120], [0, -170]], TELAS.marron, 8, false); forma([[-12, -166], [0, -206], [12, -166]], { f: '#D5DCDD', ...s }); }
  else if (n === 'fusil') { linea([[-30, 34], [26, -130]], TELAS.marron, 13, false); linea([[10, -84], [34, -156]], '#555', 7, false); }
  else if (n === 'libro') { forma([[-40, -26], [0, -16], [0, 30], [-40, 20]], { f: '#EFE5CC', ...s }); forma([[40, -26], [0, -16], [0, 30], [40, 20]], { f: '#E2D5B5', ...s }); linea([[-30, -8], [-10, -2]], '#998', 3); linea([[30, -8], [10, -2]], '#998', 3); }
  else if (n === 'papel' || n === 'carta') { caja4(-24, -44, 54, 66, { f: '#EFE5CC', ...s }); for (const y of [-28, -14, 0]) linea([[-14, y], [20, y]], '#8d866f', 3); }
  else if (n === 'bandera') { linea([[0, 60], [0, -190]], TELAS.marron, 9, false); const o = i => on(t - i * .12, .9, 8); for (const [i, c] of ['#D0202E', '#F7F2E6', '#D0202E'].entries()) forma([[i * 48, -186 + o(i)], [i * 48 + 48, -186 + o(i + 1)], [i * 48 + 48, -92 + o(i + 1)], [i * 48, -92 + o(i)]], { f: c, l: null }); forma([[0, -186], [72, -186 + o(1.5)], [144, -186 + o(3)], [144, -92 + o(3)], [72, -92 + o(1.5)], [0, -92]], { ...s }); }
  else if (n === 'catalejo') con(0, 0, -.15, 1, () => { caja4(0, -10, 50, 20, { f: TELAS.amarillo, ...s }); caja4(50, -14, 40, 28, { f: TELAS.marron, ...s }); });
  else if (n === 'martillo' || n === 'pala' || n === 'pico') { linea([[0, 26], [0, -92]], TELAS.marron, 10, false); n === 'pala' ? forma([[-20, -92], [20, -92], [16, -136], [0, -148], [-16, -136]], { f: '#A8AEB1', ...s }) : n === 'pico' ? forma([[-58, -78], [0, -108], [58, -78], [0, -90]], { f: '#A8AEB1', c: true, ...s }) : caja4(-30, -116, 60, 30, { f: '#8C9295', ...s }); }
  else if (n === 'microfono') { linea([[0, 24], [0, -16]], '#333', 13, false); ovalo(0, -28, 15, 17, { f: '#8C9295', ...s }); }
  else if (n === 'celular') { caja4(-15, -44, 32, 56, { f: '#1f2430', ...s }); caja4(-9, -37, 20, 40, { f: '#8FD0DD', l: null }); }
  else if (n === 'copa') { forma([[-20, -50], [20, -50], [8, -18], [-8, -18]], { f: TELAS.amarillo, ...s }); linea([[0, -18], [0, 4]], TELAS.amarillo, 7); }
  else if (n === 'antorcha') { linea([[0, 40], [0, -50]], TELAS.marron, 12, false); for (const [r, c] of [[30, '#E2662C'], [17, '#F6C445']]) forma([[-r * .7, -54], [-r, -54 - r], [on(t, 2.3, 8), -60 - r * 2.3], [r, -54 - r], [r * .7, -54]], { f: c, l: null, c: true }); }
  else if (n) { g.font = "74px 'Segoe UI Emoji'"; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#000'; g.fillText(n, 0, -24); }
}
/* Dibuja una persona parada en (0,0). e = {pose, cara, mira, andando (distancia caminada), vel} */
function persona(a, e, t) {
  const c = tela(a.color), piel = PIELES[a.piel] || PIELES.trigue, p = e.pose, falda = ['pollera', 'vestido', 'habito'].includes(a.ropa), pant = tela(a.pantalon || (['uniforme', 'casaca'].includes(a.ropa) ? 'blanco' : a.ropa === 'saco' ? a.color : 'negro'));
  const resp = on(t + (a.n || 0), .28, 1), and = e.vel, f = e.andando / 62, HX = 0; let pi = p.pi, pd = p.pd, mi = p.mi, md = p.md, baja = p.baja;
  if (and > .01) { const z = q => [Math.sin(q) * 62, 150 - Math.max(0, Math.cos(q)) * 34]; pi = mezP(pi, z(f), and); pd = mezP(pd, z(f + Math.PI), and); if (!a.mano) md = mezP(md, [20 + Math.sin(f) * 46, 122], and); mi = mezP(mi, [-6 - Math.sin(f) * 46, 122], and); baja -= Math.abs(Math.sin(f)) * 9 * and; }
  g.save(); g.scale(e.mira, 1); if (p.giro) { g.translate(0, -90); g.rotate(p.giro); g.translate(0, 90); }
  g.translate(HX, -160 + baja * (p.giro ? .2 : 1));
  if (!p.giro && Math.abs(baja) > 0 && !(baja < 0)) { const r = baja; pi = [pi[0], Math.min(pi[1], 150 - r * .0 - (pi[1] === 150 ? r : 0))]; pd = [pd[0], Math.min(pd[1], 150 - (pd[1] === 150 ? r : 0))]; }
  const bota = ['uniforme', 'casaca', 'armadura'].includes(a.ropa) ? '#1f1d22' : '#3A2A20';
  const pierna = (x, q, k) => { const m = miembro(x, 0, q, 78, -1, k, 27); con(m[0], m[1], 0, 1, () => forma([[-14, -12], [12, -12], [32, 6], [30, 14], [-16, 14]], { f: bota, c: false, w: 4 })); };
  if (!(falda && a.ropa === 'habito')) pierna(-18, pi, falda ? piel : tono(pant, -.18)); if (!(falda && a.ropa === 'habito')) pierna(18, pd, falda ? piel : pant);
  g.rotate(p.inc); const hy = -140 - resp * 2, manga = a.ropa === 'pollera' ? TELAS.blanco : a.ropa === 'chaleco' ? TELAS.blanco : c;
  miembro(-44, hy, mi, 76, codo(mi, 1), tono(rgbHex(manga), -.2), 27, piel);
  vestir(a, c);
  con(4, -166 - 52 - resp * 2.5, p.cab, 1, () => { forma([[-16, 40], [16, 40], [18, 64], [-18, 64]], { f: tono(piel, -.12), l: null }); cabeza(a, piel, e.cara, t, p.boca); });
  if (a.ropa === 'poncho') { const [, m] = doblar(40, hy + 26, 40 + md[0], hy + md[1], 76, -1); miembro(56, hy + 50, [m[0] - 56, m[1] - hy - 50], 60, codo(md, -1), c, 26, piel); if (a.mano) con(m[0], m[1], lim(Math.atan2(md[1], md[0]) * .25, -.4, .4), 1, () => enMano(a.mano, t)); }
  else { const m = doblar(44, hy, 44 + md[0], hy + md[1], 76, codo(md, -1))[1]; if (a.mano) con(m[0], m[1], lim(Math.atan2(md[1], Math.abs(md[0])) * .25 - p.inc * .5, -.5, .5), 1, () => enMano(a.mano, t)); miembro(44, hy, md, 76, codo(md, -1), manga, 28, piel); }
  g.restore();
}
const mezP = (a, b, p) => [mez(a[0], b[0], p), mez(a[1], b[1], p)];
