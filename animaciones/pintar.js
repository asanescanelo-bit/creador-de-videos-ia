/* PINTAR: herramientas para las tomas a medida. Coordenadas de pantalla: 1080 x 1920. Todo depende de lo que recibe y de T. */
const mezcla = (a, b, p) => { const f = c => { const n = parseInt(rgbHex(c).slice(1), 16); return [n >> 16, n >> 8 & 255, n & 255]; }, x = f(a), y = f(b); return '#' + x.map((v, i) => Math.round(lim(mez(v, y[i], lim(p)), 0, 255)).toString(16).padStart(2, '0')).join(''); };
/* Fondo completo con varios colores de arriba hacia abajo */
function degradado(colores, y0 = -200, y1 = 2120) { const z = g.createLinearGradient(0, y0, 0, y1); colores.forEach((c, i) => z.addColorStop(i / Math.max(1, colores.length - 1), c)); g.fillStyle = z; g.fillRect(-400, -400, 1880, 2720); }
/* Luz suave que se suma a lo que hay debajo */
function resplandor(x, y, r, color = '#FFE3A0', fuerza = .6) {
  if (r <= 0 || fuerza <= 0) return; const c = rgbHex(color), z = g.createRadialGradient(x, y, 0, x, y, r); z.addColorStop(0, c + Math.round(lim(fuerza) * 255).toString(16).padStart(2, '0')); z.addColorStop(1, c + '00');
  g.save(); g.globalCompositeOperation = 'lighter'; g.fillStyle = z; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.restore();
}
/* Planeta, celula o bola con volumen. luz: angulo de donde viene la luz. dentro(): dibujo recortado a la esfera (continentes, manchas) */
function esfera(x, y, r, color, { luz = -2.3, dentro, sombra = .55, w = 5 } = {}) {
  if (r <= 1) return; ovalo(x, y, r, r, { f: color, l: null, j: 0 }); g.save(); g.beginPath(); g.arc(x, y, r, 0, 7); g.clip(); if (dentro) con(x, y, 0, 1, dentro);
  const z = g.createRadialGradient(x + Math.cos(luz) * r * .5, y + Math.sin(luz) * r * .5, r * .2, x + Math.cos(luz) * r * .2, y + Math.sin(luz) * r * .2, r * 1.35); z.addColorStop(0, 'rgba(255,255,255,.16)'); z.addColorStop(.35, 'rgba(0,0,0,0)'); z.addColorStop(1, `rgba(6,8,20,${sombra})`); g.fillStyle = z; g.fillRect(x - r, y - r, 2 * r, 2 * r); g.restore();
  if (w) ovalo(x, y, r, r, { w, j: .8 });
}
function estrellas(n = 110, semilla = 1) { for (let i = 0; i < n; i++) { const r = 1.2 + ruido(i + semilla) * 2.6; alfa(.35 + .5 * Math.abs(on(T + i, .12 + ruido(i) * .2, 1)), () => { g.fillStyle = i % 7 ? '#F4EAD5' : '#F5C84C'; g.beginPath(); g.arc(ruido(i * 2 + semilla) * 1400 - 160, ruido(i * 3 + semilla + 5) * 2200 - 140, r, 0, 7); g.fill(); }); } }
/* Orbita inclinada: devuelve [x, y, delante] del cuerpo en el angulo a, y la dibuja si se pide */
function orbita(x, y, rx, ry, a, color) { if (color) alfa(.5, () => ovalo(x, y, rx, ry, { l: color, w: 3, j: 0 })); return [x + Math.cos(a) * rx, y + Math.sin(a) * ry, Math.sin(a) > 0]; }
/* Parte de un camino: recorrido(puntos, 0.4) entrega los puntos hasta el 40 % */
function recorrido(pts, p) {
  const L = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1])), total = L.reduce((a, b) => a + b, 0); let queda = total * lim(p); const r = [pts[0]];
  for (let i = 0; i < L.length; i++) { if (queda >= L[i]) { r.push(pts[i + 1]); queda -= L[i]; } else { const k = queda / (L[i] || 1); r.push([mez(pts[i][0], pts[i + 1][0], k), mez(pts[i][1], pts[i + 1][1], k)]); break; } } return r;
}
function flecha(pts, p = 1, color = TINTA, w = 12) { if (p <= .02) return; const r = recorrido(pts, p), b = r[r.length - 1], a = r[r.length - 2] || b, an = Math.atan2(b[1] - a[1], b[0] - a[0]); if (r.length > 1) linea(r, color, w, r.length > 2); con(b[0], b[1], an, 1, () => forma([[-w * 1.6, -w * 1.5], [w * 1.5, 0], [-w * 1.6, w * 1.5]], { f: color, l: null })); }
/* Nombre de una parte, con su linea hasta el punto que señala */
function rotulo(txt, x, y, hx, hy, p = 1, color = TINTA) { if (p <= 0) return; linea(recorrido([[hx, hy], [x, y]], lim(p * 1.6)), color, 4, false); ovalo(hx, hy, 8, 8, { f: color, l: null }); if (p > .4) alfa(lim((p - .4) * 3), () => { g.font = "700 50px Bahnschrift,'Arial Narrow'"; const w = Math.min(420, g.measureText(txt).width) + 36; caja4(x - w / 2, y - 38, w, 76, { f: '#F4EAD5', l: '#2A2320', w: 4 }); letrero(txt, x, y + 2, { t: 50, color: '#2A2320', ancho: w - 28 }); }); }
/* n cosas chicas con vida propia: fn(i, azar, ciclo 0-1) */
function particulas(n, fn, vel = .25) { for (let i = 0; i < n; i++) fn(i, ruido(i + .5), (T * vel * (.6 + .8 * ruido(i + 7)) + ruido(i * 3)) % 1); }
/* Cambia un dibujo por otro: transicion('cortina' | 'fundido' | 'crece', p, antes, despues). La cortina avanza de izquierda a derecha con un borde */
function transicion(tipo, p, antes, despues) {
  p = lim(p); if (p <= 0) return antes(); if (p >= 1) return despues();
  if (tipo === 'fundido') { antes(); alfa(p, despues); return; } antes(); g.save(); g.beginPath();
  if (tipo === 'crece') g.arc(540, 1100, 1400 * p, 0, 7); else g.rect(-200, -200, 1480 * p, 2320); g.clip(); despues(); g.restore(); if (tipo !== 'crece') linea([[-200 + 1480 * p, -200], [-200 + 1480 * p, 2120]], '#F4EAD5', 14, false);
}
/* Siluetas anonimas: da escala y sirve de multitud */
function gente(x, y, n = 5, s = .5, color = '#2A2B33', paso = 60) { for (let i = 0; i < n; i++) con(x + i * paso + ruido(i) * 20, y + ruido(i + 4) * 10, 0, s * (.9 + ruido(i + 2) * .2), () => { ovalo(0, -262, 34, 38, { f: color, l: null }); forma([[-52, 0], [-60, -150], [-44, -216], [44, -216], [60, -150], [52, 0], [8, 0], [0, -90], [-8, 0]], { f: color, l: null }); }); }
/* Una persona de papel completa dentro de una toma */
function titere(aspecto, x, y, s = 1, gesto = 'quieto', cara = 'neutra', mira = 1) { con(x, y, 0, s, () => persona(aspecto, { pose: { ...Q, ...(POSES[gesto] || POSES.quieto)(T) }, cara, mira, andando: 0, vel: 0 }, T)); }
