/* Motor de animacion. Todo depende del segundo t: seek(t) dibuja ese instante exacto.
   anim(selector, inicio, duracion, {propiedad:[desde,hasta]}, curva, paso)
   Propiedades: x y (px) s sx sy (escala) r (grados) ry (giro 3D) o (opacidad) draw (trazo 0-1) clip (revelado 0-1) num (contador) */
const C = {
  lin: p => p, out: p => 1 - Math.pow(1 - p, 4), inn: p => p * p * p,
  io: p => p < .5 ? 8 * p ** 4 : 1 - Math.pow(-2 * p + 2, 4) / 2,
  back: p => 1 + 2.3 * Math.pow(p - 1, 3) + 1.3 * Math.pow(p - 1, 2),
  golpe: p => 1 - Math.exp(-7 * p) * Math.cos(11 * p) * (1 - p)
};
const pistas = new Map(), escenas = [], cada = [];
const $$ = q => typeof q === 'string' ? [...document.querySelectorAll(q)] : [q];
function anim(q, ini, dur, props, curva = 'out', paso = 0) {
  const els = $$(q); if (!els.length) throw Error('No existe: ' + q);
  els.forEach((el, i) => { if (!pistas.has(el)) pistas.set(el, []); pistas.get(el).push({ ini: ini + i * paso, dur, props, f: C[curva] }); });
}
/* entrada: tipo de transicion con la que aparece la escena */
function escena(id, ini, fin, entrada = 'corte', dur = .5) {
  const el = document.getElementById(id); el.style.zIndex = escenas.length + 1; escenas.push({ el, ini, fin, entrada, dur });
}
const recorte = {
  corte: () => 'none',
  circulo: p => `circle(${p * 112}% at 50% 42%)`,
  sube: p => `inset(${(1 - p) * 100}% 0 0 0)`,
  lado: p => `polygon(0 0, ${p * 135}% 0, ${p * 135 - 35}% 100%, 0 100%)`,
  puerta: p => `inset(0 ${(1 - p) * 50}% 0 ${(1 - p) * 50}%)`
};
function seek(t) {
  for (const e of escenas) {
    const ve = t >= e.ini && t < e.fin; e.el.style.visibility = ve ? 'visible' : 'hidden'; if (!ve) continue;
    const p = Math.min(1, (t - e.ini) / e.dur); e.el.style.clipPath = p >= 1 ? 'none' : recorte[e.entrada](C.io(p));
  }
  for (const [el, ps] of pistas) {
    const v = {};
    for (const k of ps) {
      const p = k.f(Math.max(0, Math.min(1, (t - k.ini) / k.dur)));
      for (const n in k.props) if (!(n in v) || t >= k.ini) v[n] = k.props[n][0] + (k.props[n][1] - k.props[n][0]) * p;
    }
    const S = el.style;
    if ('x' in v || 'y' in v || 's' in v || 'sx' in v || 'sy' in v || 'r' in v || 'ry' in v)
      S.transform = `translate(${v.x || 0}px,${v.y || 0}px) ` + ('ry' in v ? `rotateY(${v.ry}deg) ` : '') + `rotate(${v.r || 0}deg) scale(${(v.s ?? 1) * (v.sx ?? 1)},${(v.s ?? 1) * (v.sy ?? 1)})`;
    if ('o' in v) S.opacity = v.o;
    if ('draw' in v) { S.strokeDasharray = '1 1'; S.strokeDashoffset = 1 - v.draw; S.visibility = v.draw > .001 ? 'inherit' : 'hidden'; }
    if ('clip' in v) S.clipPath = `inset(-20% ${(1 - v.clip) * 105 - 5}% -20% -5%)`;
    if ('num' in v) el.textContent = el._fmt ? el._fmt(v.num) : Math.round(v.num);
  }
  cada.forEach(f => f(t));
}
/* Subtitulos: grupos cortos, palabra actual resaltada */
function subtitulos(palabras, caja) {
  const g = []; let a = [];
  palabras.forEach((w, i) => {
    a.push(w); const L = a.map(z => z[2]).join(' ').length, sig = palabras[i + 1];
    if (!sig || /[.?!,…]$/.test(w[2]) || L + sig[2].length > 19 || a.length >= 4) { g.push(a); a = []; }
  });
  g.forEach((b, i) => {
    b.ini = b[0][0] - .06; const fin = b[b.length - 1][1] + .6;
    b.fin = g[i + 1] ? Math.min(g[i + 1][0][0] - .06, fin) : fin;
  });
  let ult = null;
  cada.push(t => {
    const b = g.find(z => t >= z.ini && t < z.fin);
    if (b !== ult) { ult = b; caja.innerHTML = ''; if (b) b.forEach(w => { const s = document.createElement('span'); s.textContent = w[2]; caja.append(s, ' '); }); }
    caja.style.opacity = b ? 1 : 0; if (!b) return;
    const p = C.back(Math.min(1, (t - b.ini) / .18)); caja.style.transform = `translateX(-50%) scale(${.86 + .14 * p})`;
    [...caja.children].forEach((s, i) => s.className = t >= b[i][0] - .04 && (i === b.length - 1 || t < b[i + 1][0] - .04) ? 'on' : '');
  });
}
/* Achica cualquier titulo (.c) que no entre en el ancho seguro, contando cuanto crece al animarse */
function ajustar(max = 960) {
  document.querySelectorAll('.c').forEach(el => {
    const r = document.createRange(); r.selectNodeContents(el); el.style.whiteSpace = 'nowrap';
    const w = Math.max(...[...r.getClientRects()].map(q => q.width));
    if (w > max) el.style.fontSize = parseFloat(getComputedStyle(el).fontSize) * max / w + 'px';
  });
}
