/* CUENTO: hace actuar a los personajes en sus lugares, al ritmo de la voz.
   La ficha trae actores, actos (lugar, objetos, elenco) y escenas (frase, acciones, camara). Todo se calcula para el segundo t. */
const enPeru = (lon, lat) => [(lon + 81.33) * 39.4, (-.04 - lat) * 40];
const U = 10.8;                                  // 100 unidades = ancho de la pantalla
const MOVER = new Set(['camina', 'corre', 'entra', 'sale', 'mueve', 'vuela']);
const ALTO = 9.2;                                // y de 0 (suelo) a 100 (cerca del texto)
const DUR_OBJ = { dispara: .9, aparece: .6, desaparece: .5, cae: .7, se_hunde: 3, tiembla: 1.2, gira: 1, crece: .9, encoge: .9, activa: 1.3, humea: 99, late: 99, brilla: 99, vibra: 99 };
const avisar = x => { const m = String(x); if (!AVISOS.includes(m)) AVISOS.push(m); };

/* Convierte las acciones escritas en palabras a una linea de tiempo por cada cosa */
function preparar(F) {
  F.actos.forEach((a, i) => { a.esc = F.escenas.filter(e => e.acto === i); a.ini = i ? a.esc[0].ini : 0; });
  F.actos.forEach((a, i) => { a.fin = F.actos[i + 1] ? F.actos[i + 1].ini : 1e9; });
  F.actos.forEach(a => {
    if (a.recurso === 'comparacion') {   // cada lado es un acto pequeño con sus propias cosas
      a.sub = (a.lados || []).slice(0, 2).map((s, i) => { const ids = new Set([...(s.objetos || []), ...(s.elenco || [])].map(x => x.id)), q = [`lado${i + 1}`, s.id]; const ap = a.esc.flatMap(e => e.acciones || []).find(c => q.includes(c.quien) && c.hace === 'aparece');
        return { ...s, ini: a.ini, fin: a.fin, desde: ap && ap.t, esc: a.esc.map(e => ({ ...e, camara: { a: 'fija' }, acciones: (e.acciones || []).filter(c => ids.has(c.quien)) })) }; });
      a.sub.forEach(s => armarActo(F, s)); a.cosas = Object.assign({}, ...a.sub.map(s => s.cosas)); return;
    }
    if (a.recurso === 'toma' || a.recurso === 'grafico') {
      a.cosas = {}; const C = a.esc.flatMap(e => (e.acciones || []).map(c => ({ ...c, t: c.t ?? e.ini, fin: e.fin }))).sort((x, y) => x.t - y.t); a.k = C.map(c => c.t);
      a.avances = C.filter(c => c.hasta !== undefined).map(c => ({ t: c.t, v: lim(+c.hasta || 0), d: Math.max(.6, Math.min(3, c.fin - c.t - .2)) })); return;
    }
    armarActo(F, a);
  });
}
function armarActo(F, a) {
    a.cosas = {}; const pon = (x, es) => { a.cosas[x.id] = { ...x, es, x: x.x ?? 50, y: x.y || 0, mir: x.mira === 'izquierda' ? -1 : 1, gestos: [], mov: [], act: [], ver: [], caras: [], giros: [] }; };
    (a.objetos || []).forEach(o => pon(o, 'obj')); (a.elenco || []).forEach((e, n) => pon({ ...F.actores[e.id], n, ...e }, 'per'));
    a.esc.forEach(e => {
      let ant = e.ini; const D = e.fin - e.ini, n = (e.acciones || []).length;
      (e.acciones || []).forEach((c, j) => {
        const k = a.cosas[c.quien]; if (!k) return avisar(`no está en el lugar: ${c.quien}`);
        const W = limpio(c.cuando || '').split(' ').filter(Boolean), h = W.length && e.palabras.find(p => limpio(p[2]) === W[0] && p[0] >= ant - .2) || W.length && e.palabras.find(p => W.includes(limpio(p[2])));
        let t = c.t ?? (h ? h[0] - .12 : e.ini + D * (j + .15) / (n + .3)); t = Math.max(a.ini, t);   // c.t lo fija sonido.relojes: el mismo instante para ver y oir
        ant = Math.max(ant, t); const um = k.mov[k.mov.length - 1], ult = () => um ? um.b : k.x, alt = um ? um.yb : k.y;
        if (MOVER.has(c.hace)) {
          let de = ult(), b = c.a, libre = a.fin - t - .1;
          if (c.hace === 'entra') { const iz = c.desde ? c.desde === 'izquierda' : (b ?? de) <= 50; b = b ?? de; de = iz ? -28 : 128; if (!k.ver.length && !k.mov.length) k.x = de; }
          if (c.hace === 'sale') b = c.hacia ? (c.hacia === 'izquierda' ? -34 : 134) : (de < 50 ? -34 : 134);
          b = b ?? de; const yb = c.y ?? alt, v = { corre: 52, mueve: 24, vuela: 30 }[c.hace] || 27; k.mov.push({ t, d: Math.max(.45, Math.min(Math.hypot(b - de, yb - alt) / v, Math.max(.6, libre))), a: de, b, ya: alt, yb, vuela: c.hace === 'vuela' });
          if (k.es === 'per') k.gestos.push({ t, n: c.hace === 'corre' ? 'corre' : 'quieto' });
        } else if (c.hace === 'aparece' || c.hace === 'desaparece') k.ver.push({ t, v: c.hace === 'aparece' });
        else if (c.hace === 'se_convierte') { const z = a.cosas[c.en]; if (!z) return avisar(`no está en el lugar: ${c.en}`); k.ver.push({ t, v: false }); z.ver.push({ t: t + .12, v: true }); z.x = ult(); z.y = alt; }
        else if (c.hace === 'mira') k.giros.push({ t, v: c.hacia === 'izquierda' ? -1 : 1 });
        else if (k.es === 'per') { if (!POSES[c.hace]) return avisar('gesto desconocido: ' + c.hace); k.gestos.push({ t, n: c.hace }); }
        else k.act.push({ t, n: c.hace, d: DUR_OBJ[c.hace] || 1.3, f: c.factor });
        if (c.cara) k.caras.push({ t, v: c.cara });
        if (c.mano !== undefined) (k.manos ||= []).push({ t, v: c.mano });
      });
    });
    for (const k of Object.values(a.cosas)) {
      const G = []; k.gestos.sort((x, y) => x.t - y.t).forEach((z, i, L) => { G.push(z); const d = PASAJERAS[z.n], s = L[i + 1]; if (d && (!s || s.t > z.t + d + .3)) G.push({ t: z.t + d, n: 'quieto' }); });
      k.gestos = [{ t: -9, n: POSES[k.pose] ? k.pose : 'quieto' }, ...G]; if (k.ver.length && k.ver[0].v) k.oculto = true;
    }
}
const ultimo = (L, t) => { let r; for (const z of L || []) if (z.t <= t) r = z; return r; };
function lugarDe(k, t) {
  let x = k.x, y = k.y || 0, inc = 0, andado = 0, vel = 0, dir = 0;
  for (const m of k.mov) { if (t < m.t) break; const p = lim((t - m.t) / m.d), q = p < .5 ? 2 * p * p * .9 + p * .1 : 1 - (2 * (1 - p) ** 2 * .9 + (1 - p) * .1); x = mez(m.a, m.b, q); y = mez(m.ya ?? y, m.yb ?? y, q); if (m.vuela && p < 1) { y += Math.sin(p * Math.PI) * 3 + Math.sin(p * Math.PI * 4) * 1.2; inc = lim(((m.yb - m.ya) / (Math.abs(m.b - m.a) + 20)), -.6, .6) * Math.sin(p * Math.PI); } andado += Math.abs(m.b - m.a) * q * U; vel = p < 1 ? lim(Math.min(p, 1 - p) * 8) : 0; dir = Math.sign(m.b - m.a) || dir; }
  const gi = ultimo(k.giros, t), um = ultimo(k.mov, t); return { x, alto: y, inc, andado, vel, mira: gi && (!um || gi.t > um.t) ? gi.v : dir || k.mir };
}
const FLOTA = new Set(['barca', 'buque', 'velero', 'caballito']);
/* Donde esta parada una cosa: suelo, agua, aire o encima de otra */
function sitio(a, k, t) {
  const L = lugarDe(k, t), s = k.escala || 1; let y = PISO + (k.profundidad || 0) * 60, r = 0;
  if (k.en && a.cosas[k.en]) { const b = a.cosas[k.en], z = sitio(a, b, t), o = OBJ[b.tipo] || {}; return { ...L, x: z.x + (L.x - 50) * U * .5 * z.s, y: z.y - (o.cub || o.h || 0) * z.s + 4, r: z.r, s: s * (['buque', 'velero'].includes(b.tipo) ? .62 : b.tipo === 'caballo' ? .86 : 1), mira: k.mov.length || k.giros.length ? L.mira : z.mira * k.mir }; }
  if (a.lugar === 'mar' && (k.es === 'obj' ? FLOTA.has(k.tipo) : true)) { y = PISO + 34 + on(t + L.x, .22, 9); r = on(t + L.x * .3, .17, .022); if (k.es === 'per') y += 190; }
  if (L.alto > .5 && a.lugar !== 'aire') { y -= L.alto * ALTO; if (a.lugar === 'bajo_agua' || a.lugar === 'espacio') { y += on(t + L.x, .22, 10); r = on(t + L.x, .13, .025); } }
  r -= (L.inc || 0) * (L.mira < 0 ? -1 : 1) * .7;
  if (a.lugar === 'aire') { y = 1080 - L.alto * 4 + (k.profundidad || 0) * 120 + on(t + L.x, .25, 18); r = on(t, .2, .03); }
  return { ...L, x: L.x * U, y, r, s };
}
function visto(k, t) { const v = ultimo(k.ver, t); if (!v) return k.oculto ? 0 : 1; const p = lim((t - v.t) / .45); return v.v ? p : 1 - p; }
function dibujaObj(a, k, t) {
  const v = visto(k, t); if (v <= 0) return; const z = sitio(a, k, t), o = OBJ[k.tipo], c = ultimo(k.act, t), p = c ? lim((t - c.t) / c.d) : 0; let s = z.s * (v < 1 ? Math.max(.01, rebota(v)) : 1), dx = 0, dy = 0, r = z.r;
  if (c) { if (c.n === 'tiembla' && p < 1) dx = Math.sin(t * 60) * 9 * (1 - p); if (c.n === 'cae') dy = -900 * (1 - p) ** 2 - Math.abs(Math.sin(p * 9)) * 30 * (1 - p); if (c.n === 'se_hunde') { dy = suave(p) * 620; r += suave(p) * .3; } if (c.n === 'gira') r += suave(p) * Math.PI * 2; if (c.n === 'late') s *= 1 + .1 * Math.max(0, Math.sin(t * 7.5)) ** 3; if (c.n === 'vibra') { dx = Math.sin(t * 47) * 5; dy = Math.cos(t * 39) * 4; } }
  for (const q of k.act) if (q.t <= t && (q.n === 'crece' || q.n === 'encoge')) s *= mez(1, lim(+q.f || (q.n === 'crece' ? 1.45 : .55), .15, 3), rebota(lim((t - q.t) / q.d)));
  else if (k.act.length && k.act[0].n === 'cae') dy = -2400;
  const d = { ...k, t: t - a.ini, p, accion: c && c.n, andado: z.andado, vel: z.vel }; if (!c && k.act.some(q => q.n === 'activa')) { d.accion = 'espera'; d.p = 0; }
  const volteable = !/cartel|numero|periodico|pergamino|barras|urna|bandera|mapa|emoji|propio|balanza|lapida|saco|muro|casa|iglesia/.test(k.tipo);
  const br = k.act.filter(q => q.n === 'brilla' && q.t <= t).pop(); if (br) resplandor(z.x, z.y - (o ? o.h : 300) * s * .5, (o ? Math.max(o.w, o.h) : 300) * s * .95, '#FFD98A', .6 * suave((t - br.t) / .6) * (.85 + on(t, .5, .15)));
  if (z.alto < 2 && !k.en && !FLOTA.has(k.tipo) && !['mar', 'aire', 'espacio'].includes(a.lugar) && o && k.tipo !== 'numero') alfa(.2 * v, () => ovalo(z.x, z.y + 4, Math.min(o.w * .46, 300) * s, 15 * s, { f: '#000000', l: null }));
  con(z.x + dx, z.y + dy, r, [s * (volteable ? z.mira : 1), s], () => { try { if (!o) throw Error('objeto desconocido'); o.d(d); } catch (x) { avisar(`objeto ${k.id} (${k.tipo}): ${x.message}`); OBJ.emoji.d({ texto: k.emoji || '📦' }); } });
}
function dibujaPer(a, k, t) {
  const v = visto(k, t); if (v <= 0) return; const z = sitio(a, k, t); let i = 0; while (k.gestos[i + 1] && k.gestos[i + 1].t <= t) i++;
  const de = j => { const G = k.gestos[j], n = G.n === 'corre' ? 'quieto' : G.n, montado = k.en && (a.cosas[k.en] || {}).tipo === 'caballo'; const p = { ...Q, ...POSES[n](Math.max(0, t - G.t) + (G.t < 0 ? t + k.n : 0)) }; if (montado) { p.pi = [30, 110]; p.pd = [62, 104]; p.baja = 10; } if (G.n === 'corre') p.inc = .16; return p; };
  let pose = de(i); const q = (t - k.gestos[i].t) / .42; if (i && q < 1) pose = mezclaPose(de(i - 1), pose, rebota(q));
  const G = k.gestos[i], ca = ultimo(k.caras, t), cara = ca && ca.t >= G.t - .05 ? ca.v : CARA_DE[G.n] || (ca && ca.v) || k.cara || 'neutra', ma = ultimo(k.manos, t), act = ma ? { ...k, mano: ma.v } : k;
  if (!['mar', 'aire', 'espacio'].includes(a.lugar) && !k.en) alfa(.22 * lim(1 - z.alto / 30), () => ovalo(z.x, z.y + 6 + z.alto * ALTO, 92 * z.s, 13 * z.s, { f: '#000000', l: null }));
  const M = k.en && (a.cosas[k.en] || {}).tipo === 'caballo'; alfa(v, () => con(z.x, z.y + (M ? 150 * z.s : 0), z.r, z.s * 1.3, () => persona(act, { pose, cara, mira: z.mira, andando: z.andado, vel: k.en && !k.mov.length ? 0 : z.vel }, t)));
}
/* Camara: enfoca a alguien, a un objeto o a todo, y pasa de uno a otro con suavidad */
function enfoque(a, e, t) {
  const c = e.camara || {}, k = a.cosas[c.a]; if (c.a === 'fija') return [540, 960, 1];
  if (!k) {   // "todo": encuadra justo a quienes estan en el lugar, medido al empezar y al terminar la frase
    let x0 = 1e9, x1 = -1e9, alto = 0; for (const q of [e.ini + .05, e.fin]) for (const z of Object.values(a.cosas)) { if (visto(z, q) < .5) continue; const p = sitio(a, z, q), o = OBJ[z.tipo] || {}, w = (z.es === 'per' ? 340 : o.w || 300) * p.s / 2; if (p.x < -40 || p.x > 1120) continue; x0 = Math.min(x0, p.x - w); x1 = Math.max(x1, p.x + w); alto = Math.max(alto, Math.max(0, PISO - p.y) + (z.es === 'per' ? 640 : o.h || 300) * p.s); }
    if (x1 < x0) return [540, 960, 1]; const s = lim(Math.min(1000 / (x1 - x0), 880 / alto), 1, 1.5), m = 540 / s; return [s > 1.01 ? lim((x0 + x1) / 2, m - 60, 1140 - m) : 540, PISO - 400 / s, s];
  }
  const z = sitio(a, k, t), o = OBJ[k.tipo] || {}, q = c.zoom || 1.35, h = k.es === 'per' ? mez(330, 480, lim((q - 1.5) / .5)) * z.s : (o.h || 300) * .55 * z.s, w = k.es === 'per' ? (q > 1.5 ? 330 : 500) * z.s : (o.w || 400) * z.s, s = lim(Math.min(q, 1180 / w), 1, 2.6);
  return [lim(z.x, 60, 1020), z.y - h, s];
}
function plano(a, e, t) {
  const c = e.camara || {}, q = lim((t - e.ini) / (e.fin - e.ini)), de = a.cosas[c.desde] && c.mueve === 'recorre' ? enfoque(a, { ...e, camara: { ...c, a: c.desde } }, t) : null, g0 = (e.acciones || []).find(x => /dispara|cae|tiembla|se_hunde|golpe/.test(x.hace));
  return (CAMARA[c.mueve] || CAMARA.quieta)(enfoque(a, e, t), q, t, de, g0 ? g0.t ?? e.ini : e.ini);
}
function camara(a, t) {
  let i = 0; while (a.esc[i + 1] && a.esc[i + 1].ini <= t) i++; const e = a.esc[i], m = e.camara || {}, libre = a.recurso === 'toma' || a.recurso === 'grafico', f = libre ? planoLibre : plano; let c = f(a, e, t); const p = suave((t - e.ini) / 1.1);
  if (i && p < 1 && !m.corte) { const b = f(a, a.esc[i - 1], a.esc[i - 1].fin); c = c.map((v, j) => mez(b[j], v, p)); }
  if (libre) { const s = Math.max(1, c[2]), mx = 540 - 540 / s + 60 * (s > 1.02), my = 960 - 960 / s + 60 * (s > 1.02); return [lim(c[0], 540 - mx, 540 + mx), lim(c[1], 960 - my, 960 + my), s]; }
  const viva = m.mueve === 'quieta' || m.a === 'fija' ? 0 : 1, z = c[2] * (1 + .03 * viva * lim((t - a.ini) / 14));
  if (a.fondo) { const k = (680 - 540 / (1 + (z - 1) * .75)) / .75; c[0] = lim(c[0], 540 - k, 540 + k); }   // el escenario dibujado mide 1360: la camara no enseña donde termina
  return [c[0] + on(t, .09, 7) * viva, c[1] + on(t, .07, 5) * viva, z];
}
/* El escenario se pinta aparte y su borde de arriba se desvanece: se funde con el cielo del momento del dia */
let LIENZO_F;
function pintaFondo(a, fondo, t) {
  const G = g; LIENZO_F = LIENZO_F || Object.assign(document.createElement('canvas'), { width: 1400, height: 1000 }); const h = LIENZO_F.getContext('2d'); h.setTransform(1, 0, 0, 1, 0, 0); h.globalCompositeOperation = 'source-over'; h.clearRect(0, 0, 1400, 1000); h.lineCap = h.lineJoin = 'round'; g = h;
  try { con(700, 980, 0, 1, () => fondo.d({ t: t - a.ini, noche: a.hora === 'noche', hora: a.hora })); } catch (x) { avisar(`fondo ${a.fondo}: ${x.message}`); } finally { g = G; }
  h.setTransform(1, 0, 0, 1, 0, 0); h.globalCompositeOperation = 'destination-in'; const d = h.createLinearGradient(0, 60, 0, 420); d.addColorStop(0, 'rgba(0,0,0,0)'); d.addColorStop(1, '#000'); h.fillStyle = d; h.fillRect(0, 0, 1400, 1000); g.drawImage(LIENZO_F, 540 - 700, PISO - 4 - 980);
}
function dibujaActo(a, t) {
  A = HORAS[a.hora] || HORAS.dia; TINTA = A.tinta; g.lineCap = g.lineJoin = 'round';
  if (RECURSO[a.recurso]) { const [x, y, s] = camara(a, t); g.save(); g.translate(540, 960); g.scale(s, s); g.translate(-x, -y); RECURSO[a.recurso](a, t); g.restore(); if (LUZ[a.luz]) LUZ[a.luz](540, 1000); if (a.frente) primerTermino(a.frente, x, t); return; }
  cielo(); const [cx, cy, z] = camara(a, t), ay = 1040, capa = (f, fn) => { const s = 1 + (z - 1) * f, x = 540 + (cx - 540) * f, y = 960 + (cy - 960) * f, yy = mez(960, ay, f); g.save(); g.translate(540, yy); g.scale(s, s); g.translate(-x, -y); fn(); g.restore(); };
  const capas = (LUGAR[a.lugar] || LUGAR.vacio)(), C = Object.values(a.cosas), sobre = k => C.filter(q => q.en === k.id);
  const fondo = a.fondo && OBJ[a.fondo];   // escenario dibujado para esta historia: reemplaza lo lejano y conserva el suelo
  for (const [f, d] of capas) if (f !== 'frente' && !(fondo && f < 1)) capa(f, d);
  if (fondo) capa(.75, () => pintaFondo(a, fondo, t));
  capa(1, () => {
    const orden = [...C.filter(k => k.es === 'obj' && !k.delante && !k.en), ...C.filter(k => k.es === 'per' && !a.cosas[k.en]), ...C.filter(k => k.es === 'obj' && k.delante)].sort((x, y) => (x.profundidad || 0) - (y.profundidad || 0));
    for (const k of orden) { if (k.es === 'obj') { sobre(k).filter(q => q.es === 'per').forEach(q => dibujaPer(a, q, t)); dibujaObj(a, k, t); sobre(k).filter(q => q.es === 'obj').forEach(q => dibujaObj(a, q, t)); } else dibujaPer(a, k, t); }
  });
  for (const [f, d] of capas) if (f === 'frente' && !fondo) capa(1, d);
  if (CLIMA[a.clima]) CLIMA[a.clima]();
  if (!a.luz || a.luz === 'natural') { const s = g.createLinearGradient(0, 1380, 0, 1920); s.addColorStop(0, '#0000'); s.addColorStop(1, 'rgba(20,14,20,.34)'); g.fillStyle = s; g.fillRect(-540, 1380, 2160, 540); }   // el suelo se oscurece hacia la camara
  else if (LUZ[a.luz]) { const e = a.esc.filter(q => q.ini <= t).pop() || a.esc[0], k = a.cosas[(e.camara || {}).a], m = k && sitio(a, k, t); LUZ[a.luz](m ? 540 + (m.x - cx) * z : 540, m ? 1040 + (m.y - (k.es === 'per' ? 340 : 160) * m.s - cy) * z : 1060); }
  if (a.frente) primerTermino(a.frente, cx, t);
}
/* Donde cae cada cosa en la pantalla en el segundo t. evaluacion.py lo usa para hallar lo cortado, lo encimado y lo minusculo */
function medirPantalla(F, t) {
  const a = F.actos.filter(q => q.ini <= t).pop() || F.actos[0], R = [], una = (s, dx, lim0, lim1) => { A = HORAS[s.hora] || HORAS.dia; const [cx, cy, z] = camara(s, t);
    for (const k of Object.values(s.cosas)) { if (visto(k, t) < .9) continue; const m = sitio(s, k, t), o = OBJ[k.tipo] || { w: 300, h: 300 }, crece = k.act.reduce((q, c) => c.t + c.d <= t && /crece|encoge/.test(c.n) ? q * (+c.f || (c.n === 'crece' ? 1.45 : .55)) : q, 1), w = (k.es === 'per' ? 190 : o.w * .9) * m.s * crece * z, h = (k.es === 'per' ? 560 : o.h * .95) * m.s * crece * z, x = 540 + (m.x - cx) * z + dx, y = 1040 + (m.y - cy) * z; R.push({ id: k.id, es: k.es, tipo: k.tipo, en: k.en, x0: x - w / 2, x1: x + w / 2, y0: y - h, y1: y, lim0, lim1 }); } };
  if (a.sub) { const s2 = a.sub[1], v2 = s2 && s2.desde !== undefined ? suave((t - s2.desde) / .7) : 1; una(a.sub[0], -270 * v2, 0, 1080 - 540 * v2); if (s2 && v2 > 0) una(s2, 270 + 540 * (1 - v2), 1080 - 540 * v2, 1080); } else if (!RECURSO[a.recurso]) una(a, 0, 0, 1080);
  return { recurso: a.recurso || 'teatro', cosas: R };
}
/* Texto: la frase completa, en tarjetas de una o dos lineas. Lo importante va grande */
function tarjetas(F) {
  const R = []; for (const e of F.escenas) {
    const W = e.palabras, marca = Array(W.length).fill(0); (e.fuerte || []).forEach((f, n) => { const z = limpio(f).split(' ').filter(Boolean); for (let i = 0; i + z.length <= W.length; i++) if (z.every((q, j) => limpio(W[i + j][2]) === q)) { for (let j = 0; j < z.length; j++) marca[i + j] = n + 1; break; } });
    const L = [], G = []; W.forEach((w, i) => { const u = G[G.length - 1], corte = i && /[.?!…:;]$/.test(W[i - 1][2]), coma = u && !marca[i] && /,$/.test(W[i - 1][2]) && u.w.map(q => q[2]).join(' ').length > 14; if (!u || u.m !== marca[i] || corte || coma) G.push({ m: marca[i], w: [w], corte }); else u.w.push(w); });
    for (const q of G) {   // renglones parejos: nunca una palabra sola colgando
      const total = q.w.map(z => z[2]).join(' ').length, n = Math.ceil(total / (q.m ? 22 : 27)), meta = total / n; let r = [], k = 0;
      for (const z of q.w) { const l = r.map(y => y[2]).join(' ').length; if (r.length && k < n - 1 && l + z[2].length / 2 + 1 > meta) { L.push({ m: q.m, w: r, corte: !k && q.corte }); r = []; k++; } r.push(z); } L.push({ m: q.m, w: r, corte: !k && q.corte });
    }
    for (let i = 0; i < L.length;) { const a = L[i], b = L[i + 1], par = b && !b.corte && (a.m !== b.m || (!a.m && b.w.length < 4)); R.push({ L: par ? [a, b] : [a] }); i += par ? 2 : 1; }
  }
  R.forEach((r, i) => { r.ini = r.L[0].w[0][0] - .08; const u = r.L[r.L.length - 1].w; r.fin = Math.min(R[i + 1] ? R[i + 1].L[0].w[0][0] - .08 : 1e9, u[u.length - 1][1] + 1.1); });
  if (R[0]) R[0].ini = -1; return R;
}
function texto(R, t) {
  const r = R.find(q => t >= q.ini && t < q.fin); if (!r) return; const sale = lim((r.fin - t) / .14); let y = r.L.length > 1 ? 290 : 350;
  for (const l of r.L) {
    const M = l.m > 0, F = s => M ? `700 ${s}px Bahnschrift,'Arial Narrow'` : `700 ${s}px 'Segoe Print','Segoe UI'`, pal = l.w.map(w => M ? w[2].toUpperCase().replace(/[.,;:]$/, '') : w[2]); let s = M ? 142 : 66;
    g.textAlign = 'left'; g.textBaseline = 'middle'; g.font = F(s); const esp = () => g.measureText(' ').width * (M ? 1 : .8), an = () => pal.reduce((n, p) => n + g.measureText(p).width, 0) + esp() * (pal.length - 1); const w0 = an(); if (w0 > 950) { s *= 950 / w0; g.font = F(s); }
    let x = 540 - an() / 2; y += s * .5; const e = esp();
    pal.forEach((p, i) => { const q = lim((t - (r.ini < 0 && i === 0 && l === r.L[0] ? -1 : l.w[i][0] - .06)) / .2), w = g.measureText(p).width; if (q > 0) { g.save(); g.globalAlpha = lim(q * 1.6) * sale; g.translate(x + w / 2, y + (1 - rebota(q)) * 34); g.scale(.86 + .14 * rebota(q), .86 + .14 * rebota(q)); g.textAlign = 'center'; g.lineJoin = 'round'; g.lineWidth = M ? 20 : 14; g.strokeStyle = A.cielo[0]; g.globalAlpha *= .75; g.strokeText(p, 0, 0); g.globalAlpha = lim(q * 1.6) * sale; g.fillStyle = M ? A.fuerte : A.texto; g.fillText(p, 0, 0); g.restore(); } x += w + e; });
    y += s * .5 + 22;
  }
}
async function armarCuento(F) {
  const c = document.createElement('canvas'); c.width = 1080; c.height = 1920; c.style.cssText = 'position:absolute;left:0;top:0'; document.body.append(c); g = c.getContext('2d');
  preparar(F); window.MEDIR = t => medirPantalla(F, t); const R = tarjetas(F), paises = F.actos.flatMap(a => [...Object.values(a.cosas), ...(a.lados || []), ...(((a.grafico || {}).datos || {}).items || [])]).map(k => (k.pais || (['bandera', 'buque'].includes(k.tipo) ? 'pe' : '')).toLowerCase()).filter(Boolean);
  F.actos.forEach(a => [...Object.values(a.cosas), ...(a.sub || []), ...(((a.grafico || {}).datos || {}).items || [])].forEach(k => { if (k.pais) k.pais = k.pais.toLowerCase(); })); await Promise.all(paises.map(cargarBandera));
  const gr = document.createElement('canvas'); gr.width = 540; gr.height = 960; const q = gr.getContext('2d'), d = q.createImageData(540, 960); let s = 7; for (let i = 0; i < d.data.length; i += 4) { s = s * 16807 % 2147483647; const v = s % 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 20; } q.putImageData(d, 0, 0);
  const ult = F.escenas[F.escenas.length - 1];
  cada.push(t => {
    T = t; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; let i = 0; while (F.actos[i + 1] && F.actos[i + 1].ini - .25 <= t) i++; const a = F.actos[i], ps = PASO[a.entra] || PASO.fundido, p = i ? lim((t - a.ini + .25) / ps.d) : 1;
    if (p < 1) ps.f(p, () => dibujaActo(F.actos[i - 1], t), () => dibujaActo(a, t)); else dibujaActo(a, t);
    const v = g.createRadialGradient(540, 980, 620, 540, 980, 1250); v.addColorStop(0, '#0000'); v.addColorStop(1, A === HORAS.dia ? '#00000030' : '#00000080'); g.fillStyle = v; g.fillRect(0, 0, 1080, 1920);
    g.drawImage(gr, 0, 0, 1080, 1920);   // quieta: si cambiara en cada cuadro, el video pesaria mas de 50 MB y Telegram no lo aceptaria
    texto(R, t); if (ult.fuente && t > ult.ini) { g.fillStyle = 'rgba(24,20,18,.62)'; g.fillRect(0, 1630, 1080, 60); letrero(ult.fuente, 540, 1660, { t: 28, color: '#F4EAD5', ancho: 960, fuente: "600 1px 'Segoe UI'" }); }
  });
}
