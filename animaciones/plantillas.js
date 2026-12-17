/* BIBLIOTECA DE PLANTILLAS GENERICAS
   Ninguna sabe de que trata el video: solo tienen casilleros (titulo, emoji, valor...) que llena la ficha.
   Agregar una plantilla = agregar una funcion a P y describirla en catalogo.json */
const PALETAS = {
  //        fondo     texto     acento    suave
  andes:  [['#F7EEDC', '#11332E', '#E4452C', '#F4B533'], ['#11332E', '#F7EEDC', '#F4B533', '#1C4B43'], ['#E4452C', '#FFF4E2', '#11332E', '#CD3B24'], ['#F4B533', '#11332E', '#C93216', '#F8C75C']],
  costa:  [['#EAF4F4', '#0B2B40', '#E8502E', '#A9D6DC'], ['#0B2B40', '#EAF4F4', '#FFC857', '#143E59'], ['#F2603F', '#FFF5EC', '#0B2B40', '#E0512F'], ['#FFC857', '#0B2B40', '#C93A20', '#FFD67F']],
  selva:  [['#F1F5E6', '#16321F', '#D9480F', '#BFD99A'], ['#16321F', '#F1F5E6', '#C5E063', '#234A2F'], ['#237A4B', '#F5FBEA', '#FFE08A', '#1D6B41'], ['#C5E063', '#16321F', '#B93C0B', '#D5EA86']],
  noche:  [['#F4EFFA', '#24163F', '#D23A70', '#CDBBEA'], ['#24163F', '#F4EFFA', '#FFB84D', '#36235C'], ['#D23A70', '#FFF3F7', '#24163F', '#BE2D60'], ['#FFB84D', '#24163F', '#A81F50', '#FFC975']],
  diario: [['#F5F3EF', '#161616', '#D7263D', '#DAD6CE'], ['#161616', '#F5F3EF', '#FFD23F', '#2C2C2C'], ['#D7263D', '#FFF6F2', '#161616', '#BF1D32'], ['#FFD23F', '#161616', '#B71C30', '#FFDF75']],
  tierra: [['#FBF1E6', '#3B1F14', '#C4501B', '#E9C9A6'], ['#3B1F14', '#FBF1E6', '#F2A65A', '#53301F'], ['#B94815', '#FFF3E4', '#3B1F14', '#A43E10'], ['#F2A65A', '#3B1F14', '#962C10', '#F6BA7E']]
};
const LETRAS = [
  { tit: "700 1em Bahnschrift,'Arial Narrow'", est: '75%', sec: "italic 700 1em Georgia", may: true },
  { tit: "400 1em Impact", est: '100%', sec: "italic 700 1em Georgia", may: true },
  { tit: "900 1em 'Segoe UI Black','Segoe UI'", est: '100%', sec: "700 1em 'Segoe Print'", may: false }
];
const LUGARES = { lima: [-77.04, -12.05], callao: [-77.12, -12.06], cusco: [-71.98, -13.52], 'machu picchu': [-72.545, -13.163], arequipa: [-71.54, -16.4], puno: [-70.02, -15.84], trujillo: [-79.03, -8.11], 'la libertad': [-78.6, -8], chiclayo: [-79.84, -6.77], lambayeque: [-79.9, -6.7], piura: [-80.63, -5.19], tumbes: [-80.45, -3.57], cajamarca: [-78.5, -7.16], iquitos: [-73.25, -3.75], loreto: [-74.5, -4.3], ayacucho: [-74.22, -13.16], huancayo: [-75.21, -12.07], junin: [-75, -11.5], ica: [-75.73, -14.07], nazca: [-74.94, -14.83], tacna: [-70.25, -18.01], moquegua: [-70.93, -17.19], huaraz: [-77.53, -9.53], ancash: [-77.6, -9.4], pucallpa: [-74.55, -8.38], ucayali: [-73.5, -9.5], huanuco: [-76.24, -9.93], apurimac: [-72.88, -13.63], 'madre de dios': [-70.5, -12], amazonas: [-78, -5.2], chachapoyas: [-77.87, -6.23], 'san martin': [-76.7, -7], tarapoto: [-76.36, -6.49], pasco: [-75.6, -10.5], huancavelica: [-75, -12.9], caral: [-77.52, -10.89] };
const PERU = 'M466 701L455 721L435 732L395 709L392 692L314 652L243 608L213 584L197 551L203 539L170 487L131 413L94 333L77 315L65 285L34 259L6 243L19 225L0 187L12 159L44 134L48 151L37 160L38 175L54 172L70 176L87 196L109 180L117 153L141 118L188 102L231 60L243 34L238 4L248 0L275 19L287 38L305 48L329 90L358 95L380 85L394 91L418 88L448 107L422 147L434 148L454 170L418 168L413 174L381 181L336 209L333 227L323 241L327 263L303 274L303 291L292 299L309 335L331 359L322 376L349 379L364 400L398 401L431 377L428 438L446 443L468 436L502 500L494 514L492 542L491 576L476 596L483 611L474 624L491 658L466 701Z';

const azar = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
const limpio = x => (x || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9ñ ]/g, '').trim();
let F, R;
const div = (p, css, txt) => { const e = document.createElement('div'); e.style.cssText = 'position:absolute;' + css; if (txt != null) e.textContent = txt; p.append(e); return e; };
const svg = (p, dentro, css = 'left:0;top:0', w = 1080, h = 1920, vb) => { const t = document.createElement('div'); t.innerHTML = `<svg width="${w}" height="${h}" viewBox="${vb || `0 0 ${w} ${h}`}" style="position:absolute;${css}">${dentro}</svg>`; const e = t.firstChild; p.append(e); return e; };
/* Caja de texto que se achica sola hasta entrar en su espacio. tipo: tit | sec | txt */
function caja(p, x, y, w, h, tipo, txt, max, color, al = 'center') {
  const c = div(p, `left:${x}px;top:${y}px;width:${w}px;height:${h}px;display:flex;align-items:center;text-align:${al};color:${color}`);
  const i = document.createElement('div'); i.style.cssText = 'width:100%;text-wrap:balance'; c.append(i);
  i.textContent = tipo === 'tit' && F.may ? String(txt).toUpperCase() : txt;
  if (tipo === 'txt') { i.style.font = "600 1em Bahnschrift,'Segoe UI'"; i.style.fontStretch = '87%'; i.style.lineHeight = 1.14; }
  else { i.style.font = F[tipo]; if (tipo === 'tit') i.style.fontStretch = F.est; i.style.lineHeight = tipo === 'tit' ? (F.may ? .98 : 1.04) : 1.12; }
  let f = max; do { i.style.fontSize = f + 'px'; f *= .95; } while (f > 18 && (i.offsetHeight > h || i.scrollWidth > w + 1));
  return c;
}
// Windows no dibuja los emojis de banderas (muestra "PE"): se usan las de la carpeta banderas (flag-icons, licencia MIT)
const pais = e => { const m = [...String(e || '')].map(q => q.codePointAt(0) - 0x1F1E6).filter(n => n >= 0 && n < 26); return m.length > 1 ? String.fromCharCode(97 + m[0], 97 + m[1]) : ''; };
function emoji(p, x, y, t, e) {
  const cod = pais(e), simbolo = e => div(p, `left:${x - t}px;top:${y - t * .66}px;width:${t * 2}px;height:${t * 1.32}px;line-height:${t * 1.32}px;font-size:${t}px;text-align:center;font-family:'Segoe UI Emoji'`, e || '✨');
  if (!cod) return simbolo(e);
  const d = div(p, `left:${x - t * .6}px;top:${y - t * .45}px;width:${t * 1.2}px;height:${t * .9}px;border-radius:${t * .08}px;overflow:hidden;box-shadow:0 10px 30px #0004`), f = new Image();
  f.style.cssText = 'width:100%;height:100%;display:block'; f.onerror = () => { f.remove(); d.style.cssText += `;overflow:visible;box-shadow:none;text-align:center;font-size:${t * .7}px;line-height:${t * .9}px`; d.textContent = '📍'; };
  f.src = `banderas/${cod}.svg`; d.append(f); return d;
}
const disco = (p, x, y, r, c) => div(p, `left:${x - r}px;top:${y - r}px;width:${2 * r}px;height:${2 * r}px;border-radius:50%;background:${c}`);
/* Entradas reutilizables */
const cae = (e, t) => anim(e, t, .8, { y: [-1100, 0], r: [-25, 0] }, 'golpe');
const salta = (e, t, r = 0) => anim(e, t, .75, { s: [0, 1], r: [-25, r] }, 'golpe');
const surge = (e, t) => anim(e, t, .4, { y: [60, 0], o: [0, 1] });
const estampa = (e, t) => anim(e, t, .45, { s: [1.7, 1], o: [0, 1] });
const crece = (e, t) => anim(e, t, .5, { s: [.6, 1], o: [0, 1] }, 'back');
const entra = (e, t, d) => anim(e, t, .5, { x: [d * 1100, 0] }, 'back');
const letra = (e, t) => [crece, estampa, surge][R() * 3 | 0](e, t);
const flota = (e, t, d) => anim(e, t + .8, Math.max(.5, d - .8), { y: [0, -26], r: [0, 5] }, 'io');

const FONDOS = [
  (s, b) => { const g = svg(s, `<g fill="${b}">${[...Array(12)].map((_, i) => `<path d="M0 0L-170 -1700H170Z" transform="rotate(${i * 30})" style="transform-box:view-box;transform-origin:0 0"/>`).join('')}</g>`, 'left:0;top:0', 1080, 1920, '-540 -800 1080 1920').firstChild; g.style.transformBox = 'view-box'; g.style.transformOrigin = '0 0'; return [g, { r: [0, 16] }]; },
  (s, b) => [svg(s, [780, 600, 420, 240].map(r => `<circle cx="540" cy="760" r="${r}" fill="none" stroke="${b}" stroke-width="56"/>`).join('')), { s: [.92, 1.12] }],
  (s, b) => [svg(s, `<defs><pattern id="pu${s.dataset.i}" width="72" height="72" patternUnits="userSpaceOnUse"><circle cx="36" cy="36" r="9" fill="${b}"/></pattern></defs><rect x="-100" y="-100" width="1300" height="2200" fill="url(#pu${s.dataset.i})"/>`), { x: [0, 60], y: [0, 60] }],
  (s, b) => [svg(s, `<g fill="${b}">${[...Array(9)].map((_, i) => `<path d="M${-900 + i * 270} 2000L${-100 + i * 270} -80H${35 + i * 270}L${-765 + i * 270} 2000Z"/>`).join('')}</g>`), { x: [-70, 70] }],
  (s, b) => [svg(s, `<path d="M-100 2000V1330L160 1120L340 1260L580 1010L770 1210L920 1110L1180 1330V2000Z" fill="${b}"/>`), { y: [70, 0] }],
  (s, b) => [svg(s, `<circle cx="60" cy="250" r="330" fill="${b}"/><circle cx="1060" cy="1560" r="430" fill="${b}"/>`), { s: [1, 1.1], r: [0, 6] }],
  (s, b) => [svg(s, `<path d="M-100 1500Q170 1370 440 1500T980 1500T1520 1500V2000H-100Z" fill="${b}"/><path d="M-100 250Q170 380 440 250T980 250T1520 250V-100H-100Z" fill="${b}"/>`), { x: [0, -240] }]
];

const P = {
  gancho(s, e, k) {
    const v = R() * 3 | 0, { t, D, c } = k;
    if (v === 0) { const d = disco(s, 540, 1080, 280, c.a), m = emoji(s, 540, 1080, 330, e.emoji); crece(d, t + .1); salta(m, t + .2); flota(m, t, D);
      surge(caja(s, 90, 180, 900, 140, 'sec', e.antetitulo || '', 110, c.t), t); letra(caja(s, 60, 330, 960, 420, 'tit', e.titulo, 300, c.t), t + .1); }
    if (v === 1) { const m = emoji(s, 540, 430, 340, e.emoji); cae(m, t); flota(m, t, D);
      surge(caja(s, 90, 720, 900, 130, 'sec', e.antetitulo || '', 100, c.a), t + .15); letra(caja(s, 60, 860, 960, 480, 'tit', e.titulo, 300, c.t), t + .25); }
    if (v === 2) { const b = div(s, `left:0;top:860px;width:1080px;height:1100px;background:${c.a}`); anim(b, t, .5, { y: [1100, 0] }); const m = emoji(s, 540, 1080, 380, e.emoji); salta(m, t + .25, -6); flota(m, t, D);
      surge(caja(s, 80, 180, 920, 130, 'sec', e.antetitulo || '', 104, c.t, 'left'), t); letra(caja(s, 80, 320, 920, 480, 'tit', e.titulo, 280, c.t, 'left'), t + .1); }
  },
  dato(s, e, k) { P.gancho(s, e, k); },
  cifra(s, e, k) {
    const { t, D, c } = k, txt = String(e.valor), m = txt.match(/\d[\d\s.,]*\d|\d/), pc = /%/.test(txt);
    if (pc && m) { const r = svg(s, `<circle cx="540" cy="600" r="370" fill="none" stroke="${c.b}" stroke-width="64"/><path class="q" pathLength="1" d="M540 230A370 370 0 0 1 540 970A370 370 0 0 1 540 230" fill="none" stroke="${c.a}" stroke-width="64"/>`); const q = r.querySelector('.q'); anim(q, t + .1, 1.1, { draw: [0, Math.min(1, parseFloat(m[0].replace(',', '.')) / 100)] }, 'io'); }
    else if (e.emoji) { const x = emoji(s, 540, 290, 190, e.emoji); cae(x, t); flota(x, t, D); }
    const n = pc ? caja(s, 270, 440, 540, 320, 'tit', txt, 300, c.t) : caja(s, 50, 430, 980, 400, 'tit', txt, 520, c.a);
    if (m) { const lit = m[0], dec = (lit.match(/[.,](\d{1,2})$/) || [, ''])[1], val = parseFloat(lit.replace(/[\s.,]/g, '')) / 10 ** dec.length, sep = (lit.replace(/[.,]\d{1,2}$/, '').match(/[\s.,]/) || [''])[0], coma = dec ? lit.at(-dec.length - 1) : '';
      const i = n.firstChild, anio = !dec && !sep && val > 1000 && val < 2100; i._fmt = x => { let [a, b] = x.toFixed(dec.length).split('.'); if (sep) a = a.replace(/\B(?=(\d{3})+(?!\d))/g, sep); return (F.may ? txt.toUpperCase() : txt).replace(F.may ? lit.toUpperCase() : lit, a + (b ? coma + b : '')); };
      anim(i, t + .1, Math.min(1, D * .5), { num: [anio ? val - 60 : 0, val] }); }
    crece(n, t + .05); surge(caja(s, 80, pc ? 1010 : 850, 920, 130, 'sec', e.unidad || '', 120, c.t), t + .35); surge(caja(s, 100, pc ? 1150 : 1000, 880, pc ? 200 : 320, 'txt', e.detalle || '', 84, c.t), t + .6);
  },
  comparacion(s, e, k) {
    const { t, c } = k, num = x => parseFloat(String(x).replace(/[^\d.,]/g, '').replace(/[.,\s](?=\d{3}\b)/g, '').replace(',', '.')) || 1, L = [e.a, e.b], mx = Math.max(...L.map(x => num(x.valor)));
    surge(caja(s, 80, 175, 920, 170, 'sec', e.titulo || '', 92, c.t), t);
    L.forEach((x, i) => { const h = Math.max(90, 590 * num(x.valor) / mx), X = 150 + i * 420, q = k.cue(x.nombre, i, 2), b = div(s, `left:${X}px;top:${1130 - h}px;width:360px;height:${h}px;border-radius:24px 24px 0 0;transform-origin:bottom;background:${i ? c.t : c.a}`);
      anim(b, q, .6, { sy: [0, 1] }, 'back'); salta(emoji(s, X + 180, 1130 - Math.min(120, h / 2), Math.min(150, h * .6), x.emoji), q + .25); surge(caja(s, X - 30, 1130 - h - 120, 420, 110, 'tit', x.valor, 110, c.t), q + .3); surge(caja(s, X - 20, 1150, 400, 180, 'txt', x.nombre, 70, c.t), q + .1); });
  },
  linea_tiempo(s, e, k) {
    const { t, D, c } = k, H = e.hitos.slice(0, 4), n = H.length, d = R() < .5, alto = 1060 / n, X = d ? 930 : 150;
    const l = svg(s, `<path pathLength="1" d="M${X} 230V${230 + alto * (n - .55)}" stroke="${c.t}" stroke-width="12" stroke-linecap="round"/>`).firstChild; anim(l, t, D * .7, { draw: [0, 1] }, 'io');
    H.forEach((h, i) => { const y = 230 + alto * i, q = k.cue(h.fecha + ' ' + h.texto, i, n), x = d ? 70 : 230, w = 780, al = d ? 'right' : 'left'; salta(disco(s, X, y + 60, 34, c.a), q); entra(caja(s, x, y - 10, w, Math.min(150, alto * .45), 'tit', h.fecha, 170, c.a, al), q, d ? 1 : -1); surge(caja(s, x, y + Math.min(150, alto * .45), w, Math.min(190, alto * .42), 'txt', h.texto, 76, c.t, al), q + .2); });
  },
  mapa(s, e, k) {
    const { t, D, c } = k, pos = LUGARES[limpio(e.lugar)], px = pos ? [(pos[0] + 81.33) * 39.4 , (-.04 - pos[1]) * 40] : null;
    surge(caja(s, 80, 170, 920, 170, 'sec', e.titulo || '', 100, c.t), t);
    const g = svg(s, `<path class="m" pathLength="1" d="${PERU}" fill="${c.b}" stroke="${c.t}" stroke-width="5" stroke-linejoin="round"/>` + (px ? `<circle class="o" cx="${px[0]}" cy="${px[1]}" r="26" fill="none" stroke="${c.a}" stroke-width="6"/><circle class="p" cx="${px[0]}" cy="${px[1]}" r="11" fill="${c.a}"/>` : ''), 'left:240px;top:400px', 600, 875, '0 0 502 732');
    anim(g.querySelector('.m'), t, .9, { draw: [0, 1] }, 'io'); if (!px) return surge(caja(s, 200, 700, 680, 220, 'tit', e.lugar, 170, c.a), t + .6);
    g.style.transformOrigin = `${px[0] * 1.195}px ${px[1] * 1.195}px`; anim(g, t + .3, D, { s: [1, 1.08] }, 'io');
    for (let q = t + .7; q < t + D; q += .9) anim(g.querySelector('.o'), q, .85, { s: [.3, 2.6], o: [1, 0] }); salta(g.querySelector('.p'), t + .6);
    const X = 240 + px[0] * 1.195, Y = 400 + px[1] * 1.195, ar = Y > 560, b = caja(s, Math.max(60, Math.min(600, X - 210)), ar ? Y - 190 : Y + 60, 420, 120, 'tit', e.lugar, 120, c.f); b.style.background = c.a; b.style.borderRadius = '20px'; b.style.padding = '0 24px'; b.style.boxSizing = 'border-box'; b.firstChild.style.fontSize = parseFloat(b.firstChild.style.fontSize) * .85 + 'px'; crece(b, t + .8);
  },
  lista(s, e, k) {
    const { t, c } = k, L = e.items.slice(0, 4), n = L.length, h = Math.min(260, 900 / n - 26), y0 = 400 + (900 - n * (h + 26)) / 2;
    letra(caja(s, 70, 175, 940, 190, 'tit', e.titulo, 150, c.t), t);
    L.forEach((x, i) => { const g = div(s, `left:70px;top:${y0 + i * (h + 26)}px;width:940px;height:${h}px;border-radius:34px;background:${i % 2 ? c.a : c.t}`); emoji(g, 135, h / 2, h * .52, x.emoji); caja(g, 270, 16, 630, h - 32, 'txt', x.texto, 84, c.f, 'left'); entra(g, k.cue(x.texto, i, n), i % 2 ? 1 : -1); });
  },
  cita(s, e, k) {
    const { t, D, c } = k, g = div(s, `left:80px;top:300px;width:920px;height:960px;border-radius:30px;background:${c.t}`); anim(g, t, .6, { y: [1400, 0], r: [9, -2] }, 'back'); div(g, `left:50px;top:20px;font:700 360px/1 Georgia;color:${c.a}`, '“');
    const q = caja(g, 80, 260, 760, 470, 'sec', e.texto, 96, c.f, 'left'), i = q.firstChild, W = i.textContent.split(/\s+/); i.textContent = ''; const sp = W.map(w => { const z = document.createElement('span'); z.textContent = w; i.append(z, ' '); return z; });
    sp.forEach((z, j) => anim(z, t + .45 + j * Math.min(.16, D * .5 / W.length), .2, { o: [.12, 1] })); surge(caja(g, 80, 780, 760, 120, 'txt', '— ' + (e.autor || ''), 58, c.a, 'left'), t + .6);
  },
  contraste(s, e, k) {
    const { t, D, c } = k, q = k.cue(e.abajo.texto, 1, 2), a = div(s, `left:0;top:0;width:1080px;height:760px;background:${c.a};overflow:hidden`); anim(a, t, .5, { y: [-760, 0] });
    const m1 = emoji(a, 540, 320, 300, e.arriba.emoji), m2 = emoji(s, 540, 940, 280, e.abajo.emoji); salta(m1, t + .2); flota(m1, t, D); flota(m2, q, D); letra(caja(a, 70, 520, 940, 200, 'tit', e.arriba.texto, 170, c.f), t + .3); salta(m2, q); letra(caja(s, 70, 1110, 940, 230, 'tit', e.abajo.texto, 170, c.t), q + .1);
  },
  causa_efecto(s, e, k) {
    const { t, c } = k, q = k.cue(e.efecto.texto, 1, 2); salta(emoji(s, 540, 320, 220, e.causa.emoji), t); surge(caja(s, 90, 480, 900, 190, 'txt', e.causa.texto, 92, c.t), t + .15);
    const f = svg(s, `<path pathLength="1" d="M540 700V830" stroke="${c.a}" stroke-width="30" stroke-linecap="round"/><path class="f" d="M470 815L540 905L610 815Z" fill="${c.a}" stroke="${c.a}" stroke-width="16" stroke-linejoin="round"/>`); anim(f.firstChild, q - .45, .35, { draw: [0, 1] }); crece(f.querySelector('.f'), q - .2);
    salta(emoji(s, 540, 1040, 220, e.efecto.emoji), q); letra(caja(s, 70, 1180, 940, 180, 'tit', e.efecto.texto, 150, c.a), q + .1);
  },
  pregunta(s, e, k) {
    const { t, D, c } = k, g = div(s, `left:0;top:130px;width:1080px;text-align:center;font:700 1150px/1 Bahnschrift;color:${c.b}`, '?'); anim(g, t, D, { s: [.9, 1.14], r: [-7, 7] }, 'lin'); letra(caja(s, 60, 360, 960, 720, 'tit', e.texto, 290, c.t), t + .1);
  },
  mito_realidad(s, e, k) {
    const { t, c } = k, q = k.cue(e.realidad, 1, 2); const eti = (y, x, f, tx, z) => { const b = caja(s, 290, y, 500, 110, 'tit', x, 100, tx); b.style.background = f; b.style.borderRadius = '18px'; crece(b, z); };
    eti(200, 'Mito', c.t, c.f, t); const m = caja(s, 90, 340, 900, 320, 'sec', e.mito, 110, c.t); surge(m, t + .15); const x = svg(s, `<path pathLength="1" d="M110 620L970 370" stroke="${c.a}" stroke-width="22" stroke-linecap="round"/>`).firstChild; anim(x, q - .45, .35, { draw: [0, 1] }); anim(m, q - .3, .4, { o: [1, .4] });
    eti(760, 'Realidad', c.a, c.f, q); letra(caja(s, 70, 900, 940, 440, 'tit', e.realidad, 190, c.t), q + .12);
  },
  cierre(s, e, k) {
    const { t, D, c } = k, d = disco(s, 540, 760, 500, c.a); anim(d, t, 1, { y: [1200, 0] }); anim(d, t + 1, D, { s: [1, 1.08] }, 'lin'); const m = emoji(s, 540, 470, 250, e.emoji); salta(m, t + .5); flota(m, t + .5, D); letra(caja(s, 130, 660, 820, 420, 'tit', e.titulo, 220, c.f), t + .7);
    if (e.fuente) { const f = caja(s, 90, 1560, 900, 90, 'txt', e.fuente, 36, c.t); surge(f, t + 1.2); }
  }
};

/* FICHA = {semilla, paleta, letras, escenas:[{plantilla, ini, fin, palabras:[[ini,fin,texto]], ...casilleros}]} */
function armar(FICHA) {
  R = azar(FICHA.semilla || 7); F = LETRAS[FICHA.letras % LETRAS.length]; const T = PALETAS[FICHA.paleta], ent = ['circulo', 'sube', 'lado', 'puerta']; let uf = -1, ue = -1, ut = -1, bolsa = []; const todas = [];
  FICHA.escenas.forEach((e, i) => {
    const s = document.createElement('section'); s.dataset.i = i; s.id = 'e' + i; document.body.append(s);
    if (!bolsa.length) { do bolsa = [0, 1, 2, 3].map(x => [R(), x]).sort((x, y) => x[0] - y[0]).map(x => x[1]); while (bolsa[0] === ut); } const it = bolsa.shift(); ut = it; const [f, t, a, b] = T[it], c = { f, t, a, b }; s.style.background = f;
    let nf; do nf = R() * FONDOS.length | 0; while (nf === uf); uf = nf; let ne; do ne = R() * 4 | 0; while (ne === ue); ue = ne;
    if (!['contraste', 'pregunta'].includes(e.plantilla)) { const [g, pr] = FONDOS[nf](s, e.plantilla === 'mapa' ? f : b); if (e.plantilla !== 'mapa') g.style.opacity = f === T[0][0] ? .45 : 1; anim(g, e.ini, e.fin - e.ini + .6, pr, 'lin'); }
    const D = e.fin - e.ini; let ant = e.ini;
    const cue = (texto, j, n) => { const W = limpio(texto).split(' ').filter(w => w.length > 3 || /\d/.test(w)); const h = e.palabras.find(p => p[0] >= ant + (j ? .35 : 0) && W.includes(limpio(p[2]))); let q = h ? h[0] - .1 : e.ini + .15 + D * .8 * j / n; q = Math.max(e.ini + .1, Math.min(q, e.fin - .7, e.ini + D * (j / n + .12))); if (j) q = Math.max(q, ant + .25); ant = q; return q; };
    escena(s.id, i ? e.ini : 0, i < FICHA.escenas.length - 1 ? e.fin + .55 : 999, i ? ent[ne] : 'corte', .45);
    const k = { t: i ? e.ini + .12 : -.4, D, c, cue }, fijo = s.children.length;
    try { P[e.plantilla](s, e, k); } catch (x) { (window.AVISOS ||= []).push(`${e.plantilla}: ${x.stack.slice(0, 400)}`); while (s.children.length > fijo) s.lastChild.remove(); P.dato(s, { antetitulo: '', titulo: e.titulo || e.voz || '', emoji: e.emoji }, k); } todas.push(...e.palabras);
  });
  const sub = document.createElement('div'); sub.id = 'sub'; sub.style.cssText = `background:${T[1][0]};color:${T[1][1]};--on:${T[1][2]}`; document.body.append(sub); subtitulos(todas, sub);
}
