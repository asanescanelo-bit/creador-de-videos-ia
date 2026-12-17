/* GRAFICOS de datos estilo recorte de papel (x: 90..990, y: 640..1340). Depende solo de o = {t, p, datos}. */
const _col = (c, d = 'azul') => TELAS[c] || (/^#[0-9a-f]{6}$/i.test(c || '') ? c : TELAS[d] || TELAS.azul);
const _fmt = v => { const n = Number.isFinite(v) ? v : 0, s = Math.abs(n % 1) > .05 && Math.abs(n) < 100 ? n.toFixed(1) : '' + Math.round(n), [a, b] = s.split('.'); return a.replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + (b ? '.' + b : ''); };
const _uni = u => u === '%' ? '%' : u ? ' ' + u : '';
const _partir = (txt, maxC = 18) => {
  const pal = String(txt || '').trim().split(/\s+/).filter(Boolean), out = [''];
  for (const w of pal) (out[out.length - 1] + ' ' + w).trim().length > maxC && out.length < 2 ? out.push(w) : out[out.length - 1] = (out[out.length - 1] + ' ' + w).trim();
  return out.filter(Boolean);
};
const _qbez = (a, c, b, u) => [((1 - u) ** 2) * a[0] + 2 * (1 - u) * u * c[0] + u * u * b[0], ((1 - u) ** 2) * a[1] + 2 * (1 - u) * u * c[1] + u * u * b[1]];

const GRAFICO = {
  curva: o => {
    const d = o?.datos || {}, p = lim(o?.p ?? 1), u = _uni(d.unidad);
    const S = (Array.isArray(d.series) && d.series.length ? d.series : [{ nombre: '', color: 'celeste', v: [0, 1] }]).slice(0, 3).map((s, i) => {
      const raw = Array.isArray(s?.v) && s.v.length ? s.v.map(n => Number(n) || 0) : [0, 0];
      return { nombre: String(s?.nombre || ''), c: _col(s?.color, ['celeste', 'rojo', 'amarillo'][i]), v: raw.length < 2 ? [raw[0], raw[0]] : raw };
    });
    const fin = S.map(s => s.v[s.v.length - 1]), res = d.resalta == null ? fin.indexOf(Math.max(...fin)) : lim(Math.round(d.resalta), 0, S.length - 1), x0 = 175, x1 = 830, y0 = 690, y1 = 1275;
    const maxV = Math.max(1, ...S.flatMap(s => s.v)), px = (i, n) => mez(x0, x1, i / (n - 1)), py = v => mez(y1, y0, lim(v / maxV, 0, 1.2));
    alfa(.22, () => { linea([[x0, y0], [x1, y0]], TINTA, 3, false); linea([[x0, (y0 + y1) / 2], [x1, (y0 + y1) / 2]], TINTA, 3, false); });
    linea([[x0, y0], [x0, y1], [x1, y1]], TINTA, 5, false);
    letrero('0', x0 - 16, y1, { t: 42, color: A.texto, ancho: 84, al: 'right' });
    letrero(_fmt(maxV), x0 - 16, y0, { t: 42, color: A.texto, ancho: 84, al: 'right' });
    const xs = Array.isArray(d.x) ? d.x : [];
    if (xs.length) letrero(String(xs[0] ?? ''), x0, 1312, { t: 42, color: A.texto, ancho: 300, al: 'left' });
    if (xs.length > 1) letrero(String(xs[xs.length - 1] ?? ''), x1, 1312, { t: 42, color: A.texto, ancho: 300, al: 'right' });
    const orden = S.map((_, i) => i).sort((a, b) => (a === res) - (b === res)), puntas = [];
    for (const i of orden) {
      const s = S[i], n = s.v.length, f = p * (n - 1), k = Math.min(n - 1, Math.floor(f)), r = f - k, esRes = i === res;
      const pts = s.v.slice(0, k + 1).map((v, j) => [px(j, n), py(v)]);
      let vAct = s.v[k];
      if (k < n - 1 && r > 0) { vAct = mez(s.v[k], s.v[k + 1], r); pts.push([mez(px(k, n), px(k + 1, n), r), py(vAct)]); }
      const tip = pts[pts.length - 1];
      if (esRes && pts.length > 1) alfa(.18, () => forma([...pts, [tip[0], y1], [x0, y1]], { f: A.fuerte, l: null, j: 0 }));
      alfa(esRes ? 1 : .6, () => { if (pts.length > 1) linea(pts, esRes ? A.fuerte : s.c, esRes ? 11 : 5, false); else ovalo(tip[0], tip[1], 5, 5, { f: s.c, l: null }); });
      puntas.push({ y: tip[1], x: tip[0], nom: s.nombre, c: esRes ? A.fuerte : s.c, esRes, vAct });
    }
    const tp = puntas.find(q => q.esRes);
    if (tp) { // Punto brillante y valor actual junto a la punta resaltada
      alfa(.32, () => ovalo(tp.x, tp.y, 20, 20, { f: A.fuerte, l: null }));
      ovalo(tp.x, tp.y, 10, 10, { f: '#FFF6D8', w: 4 });
      letrero(_fmt(tp.vAct) + u, tp.x, Math.max(664, tp.y - 50), { t: 62, color: A.fuerte, ancho: 380, al: tp.x > 740 ? 'right' : 'center' });
    }
    puntas.filter(q => q.nom).sort((a, b) => b.esRes - a.esRes).forEach((q, idx) => {   // leyenda fija arriba a la izquierda: los nombres nunca se enciman con las curvas
      const y = y0 + 34 + idx * 58; alfa(q.esRes ? 1 : .75, () => { linea([[x0 + 30, y], [x0 + 92, y]], q.esRes ? A.fuerte : q.c, q.esRes ? 10 : 6, false); letrero(q.nom, x0 + 108, y, { t: 44, color: q.esRes ? A.fuerte : A.texto, ancho: 420, al: 'left' }); });
    });
  },
  columnas: o => {
    const d = o?.datos || {}, p = lim(o?.p ?? 1), u = _uni(d.unidad);
    const items = (Array.isArray(d.items) && d.items.length ? d.items : [{ nombre: '', v: 0 }, { nombre: '', v: 0 }]).slice(0, 6);
    const n = items.length, res = d.resalta == null ? 0 : d.resalta, hayPais = items.some(it => it?.pais);
    const baseY = hayPais ? 1176 : 1244, maxH = baseY - 686, maxV = Math.max(1, ...items.map(it => Math.max(0, Number(it?.v) || 0)));
    const slot = 860 / n, bw = Math.min(120, slot * .62), span = .55;
    linea([[95, baseY], [985, baseY]], TINTA, 6, false);
    items.forEach((it, i) => {
      const cx = 110 + slot * (i + .5), val = Math.max(0, Number(it?.v) || 0), esRes = i === res;
      const d0 = n > 1 ? i * (1 - span) / (n - 1) : 0, k = suave((p - d0) / span), h = maxH * (val / maxV) * k;
      const c0 = _col(it?.color, esRes ? 'amarillo' : 'azul'), f = esRes ? c0 : tono(c0, -.32);
      if (h > .5) caja4(cx - bw / 2, baseY - h, bw, h, { f, w: esRes ? 6 : 4 });
      letrero(_fmt(val * k) + u, cx, baseY - h - 26, { t: esRes ? 58 : 46, color: esRes ? A.fuerte : A.texto, ancho: slot * .92 });
      if (it?.pais) con(cx - 45, baseY + 12, 0, 1, () => bandera(it.pais, 90, 60));
      const ls = _partir(it?.nombre || '', Math.max(8, Math.floor(slot / 16))), yN = hayPais ? 1296 : 1278;
      ls.forEach((lin, j) => letrero(lin, cx, yN + (ls.length > 1 ? (j ? 18 : -16) : 0), { t: 44, color: esRes ? A.fuerte : A.texto, ancho: slot * .92 }));
    });
  },
  pictograma: o => {
    const d = o?.datos || {}, p = lim(o?.p ?? 1);
    const total = Math.round(lim(Number(d.total) || 20, 10, 100)), parte = Math.round(lim(d.parte ?? total * .4, 0, total));
    const c = d.color ? _col(d.color, 'rojo') : A.fuerte, vis = Math.floor(p * parte + 1e-6);
    letrero(`${vis} de ${total}`, 540, 694, { t: 84, color: c, ancho: 880 });
    if (d.texto) letrero(String(d.texto), 540, 1306, { t: 44, color: A.texto, ancho: 880 });
    const cols = Math.min(10, Math.max(5, Math.ceil(Math.sqrt(total * 1.7)))), rows = Math.ceil(total / cols);
    const cw = 840 / cols, ch = 480 / rows, r = Math.min(cw, ch) * .36, w = Math.max(2, r * .09);
    const persona = (x, y, f) => { ovalo(x, y - r * .46, r * .28, r * .28, { f, w }); forma([[x - r * .36, y + r * .66], [x - r * .28, y - r * .08], [x + r * .28, y - r * .08], [x + r * .36, y + r * .66]], { f, w, c: true }); };
    for (let i = 0; i < total; i++) {
      const cx = 120 + (i % cols + .5) * cw, cy = 770 + (Math.floor(i / cols) + .5) * ch;
      const kp = i < parte ? lim(p * parte - i) : 0;
      if (kp <= 0) alfa(.24, () => persona(cx, cy, A.lejos));
      else con(cx, cy, 0, Math.max(.05, rebota(kp)), () => persona(0, 0, c));
    }
  },
  linea_tiempo: o => {
    const d = o?.datos || {}, p = lim(o?.p ?? 1);
    const hitos = (Array.isArray(d.hitos) && d.hitos.length ? d.hitos : [{ cuando: '', que: '' }, { cuando: '', que: '' }]).slice(0, 5);
    const n = hitos.length, y0 = 670, y1 = 1310, yFin = mez(y0, y1, p);
    alfa(.22, () => linea([[540, y0], [540, y1]], TINTA, 8, false));   // el camino completo se ve desde el principio: se entiende que es una linea de tiempo
    if (yFin > y0 + 2) { linea([[540, y0], [540, yFin]], TINTA, 8, false); ovalo(540, yFin, 8, 8, { f: A.fuerte, w: 3 }); }
    hitos.forEach((h, i) => {
      const hy = n > 1 ? mez(710, 1240, i / (n - 1)) : 975, kp = lim((p - (hy - y0) / (y1 - y0)) / .1);
      if (kp <= 0) return;
      const lado = i % 2 ? 1 : -1, al = lado < 0 ? 'right' : 'left', ls = _partir(h?.que || '', 18);
      con(540, hy, 0, Math.max(.01, rebota(kp)), () => {
        linea([[0, 0], [lado * 46, 0]], TINTA, 5, false); ovalo(0, 0, 15, 15, { f: A.fuerte, w: 5 });
        letrero(String(h?.cuando || ''), lado * 60, -26, { t: 40, color: A.fuerte, ancho: 360, al });
        ls.forEach((lin, j) => letrero(lin, lado * 60, 18 + j * 42, { t: 40, color: A.texto, ancho: 360, al }));
      });
    });
  },
  flujo: o => {
    const d = o?.datos || {}, p = lim(o?.p ?? 1), t = +o?.t || 0, ciclo = Boolean(d.ciclo);
    const pasos = (Array.isArray(d.pasos) && d.pasos.length ? d.pasos : [{ texto: '', emoji: '●' }, { texto: '', emoji: '●' }]).slice(0, 5);
    const n = pasos.length, nr = n <= 3 ? 88 : 72, E = ciclo ? n : n - 1;
    const pts = pasos.map((_, i) => ciclo
      ? [540 + Math.cos(-Math.PI / 2 + i * 2 * Math.PI / n) * 265, 990 + Math.sin(-Math.PI / 2 + i * 2 * Math.PI / n) * 215]
      : [mez(195, 885, n > 1 ? i / (n - 1) : .5), 990 + (n > 2 ? (i % 2 ? 68 : -68) : 0)]);
    const pos = p >= 1 ? (ciclo ? ((t * .45) % 1) * E : E) : p * E;
    const ctrl = i => { // Punto de control de la flecha curva i -> j
      const a = pts[i], b = pts[(i + 1) % n], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      if (ciclo) return [540 + (m[0] - 540) * 1.45, 990 + (m[1] - 990) * 1.45];
      return [m[0], m[1] + (i % 2 ? 90 : -90)];
    };
    for (let i = 0; i < E; i++) {
      const a = pts[i], b = pts[(i + 1) % n], c = ctrl(i), q = [...Array(13)].map((_, j) => _qbez(a, c, b, j / 12));
      linea(q, TINTA, 5, false);
      const uP = lim(1 - (nr + 18) / Math.hypot(b[0] - a[0], b[1] - a[1]), .55, .9), tp = _qbez(a, c, b, uP);
      const ang = Math.atan2(2 * (1 - uP) * (c[1] - a[1]) + 2 * uP * (b[1] - c[1]), 2 * (1 - uP) * (c[0] - a[0]) + 2 * uP * (b[0] - c[0]));
      con(tp[0], tp[1], ang, 1, () => forma([[-16, -11], [4, 0], [-16, 11]], { f: TINTA, l: null }));
    }
    pasos.forEach((s, i) => {
      const [x, y] = pts[i], dist = ciclo ? Math.min(Math.abs(pos - i), E - Math.abs(pos - i)) : Math.abs(pos - i);
      const brillo = suave(1 - lim(dist * 1.6)), sc = 1 + .16 * brillo;
      if (brillo > .02) alfa(.36 * brillo, () => ovalo(x, y, nr * sc * 1.28, nr * sc * 1.28, { f: A.fuerte, l: null }));
      con(x, y, 0, sc, () => {
        ovalo(0, 0, nr, nr, { f: brillo > .4 ? _col(s?.color, 'celeste') : tono(_col(s?.color, 'celeste'), -.25), w: brillo > .4 ? 7 : 5 });
        if (s?.emoji) { g.font = `${Math.round(nr * .92)}px 'Segoe UI Emoji'`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#000'; g.fillText(String(s.emoji), 0, 4); }
      });
      if (s?.texto) letrero(String(s.texto), x, y + nr * sc + 28, { t: 42, color: brillo > .4 ? A.fuerte : A.texto, ancho: 250 });
    });
    const ei = Math.min(E - 1, Math.floor(pos)), u = pos >= E ? 1 : pos - ei, [bx, by] = _qbez(pts[ei], ctrl(ei), pts[(ei + 1) % n], u);
    alfa(.35, () => ovalo(bx, by, 24, 24, { f: A.fuerte, l: null }));
    ovalo(bx, by, 14, 14, { f: A.fuerte, w: 4 }); ovalo(bx, by, 6, 6, { f: '#FFF6D8', l: null });
  }
};
