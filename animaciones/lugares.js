/* LUGARES. Cada lugar se pinta por capas: lo lejano se mueve menos cuando la camara avanza (paralaje).
   Agregar un lugar = una funcion en LUGAR que devuelve [[cuanto sigue a la camara, dibujo], ...] */
const PISO = 1370;
const HORAS = {
  dia:       { cielo: ['#8CC3CE', '#E9DDB9'], lejos: '#7FA39B', medio: '#5F8A78', piso: '#B99B63', piso2: '#8E7446', mar: '#3C7C8E', mar2: '#2B6073', astro: '#FBF0C4', tinta: '#2A2320', texto: '#2A2320', fuerte: '#A92E1F', luz: 0 },
  amanecer:  { cielo: ['#3F5A7A', '#F3B27A'], lejos: '#7B6A80', medio: '#54506B', piso: '#8A6750', piso2: '#604637', mar: '#42677F', mar2: '#2C4B63', astro: '#FFE0A0', tinta: '#F8EBD2', texto: '#FFF6E2', fuerte: '#FFD36B', luz: .05 },
  atardecer: { cielo: ['#4A2A44', '#E5703F'], lejos: '#7A3F4C', medio: '#55303F', piso: '#6E4334', piso2: '#4B2B25', mar: '#5B4458', mar2: '#3C2D42', astro: '#FFD27A', tinta: '#F9E6C8', texto: '#FFF3DC', fuerte: '#FFCB57', luz: .08 },
  noche:     { cielo: ['#0C1620', '#1F3C4A'], lejos: '#254352', medio: '#1B3340', piso: '#3A4A48', piso2: '#27353A', mar: '#1D4654', mar2: '#12303C', astro: '#E8D08A', tinta: '#F4EAD5', texto: '#F8F0DD', fuerte: '#F5C84C', luz: .12 }
};
let A = HORAS.noche;
const alfa = (o, fn) => { const a = g.globalAlpha; g.globalAlpha = a * o; fn(); g.globalAlpha = a; };
const onda = (y, amp, paso, v) => { const r = []; for (let x = -500; x <= 1600; x += paso) r.push([x, y + Math.sin(x * .011 + T * v) * amp + Math.sin(x * .023 - T * v * .7) * amp * .5]); return r; };
const lleno = (pts, f, l, w = 5) => { forma([...pts, [1900, 2600], [-800, 2600]], { f, l: null, j: 0 }); if (l) linea(pts, l, w); };
const cerros = (sem, y, alto, n, f) => {
  const p = []; for (let i = 0; i <= n; i++) p.push([-420 + i * 1920 / n, y - (i % 2 ? alto * (.55 + ruido(sem + i) * .45) : alto * ruido(sem + i + 9) * .3)]);
  forma([[-900, y], ...p, [1900, y], [1900, 2600], [-900, 2600]], { f, l: null, j: 0 }); alfa(.35, () => linea(p, TINTA, 4, false)); return p;
};
const nube = (x, y, s) => con(x + (T * 7 * s) % 1500, y, 0, s, () => alfa(.5, () => linea([[-70, 16], [-52, -8], [-20, -6], [4, -32], [34, -10], [66, -8], [76, 16], [-70, 16]], TINTA, 4)));
function cielo() { const z = g.createLinearGradient(0, 0, 0, PISO); z.addColorStop(0, A.cielo[0]); z.addColorStop(1, A.cielo[1]); g.fillStyle = z; g.fillRect(-900, -900, 2900, 3600); }
function astro(x = 800, y = 620) {
  if (A === HORAS.noche) for (let i = 0; i < 34; i++) alfa(.25 + .5 * Math.abs(Math.sin(T * .8 + i)), () => { g.fillStyle = TINTA; g.fillRect(ruido(i) * 1700 - 300, ruido(i + 50) * 900 - 60, 4, 4); });
  for (const [r, o] of [[190, .07], [130, .1]]) alfa(o, () => ovalo(x, y, r, r, { f: A.astro, l: null })); ovalo(x, y, 62, 62, { f: A.astro, w: 4 });
}
const pastos = (y, n = 16, c = A.medio) => { for (let i = 0; i < n; i++) { const x = -300 + ruido(i + 3) * 1700, h = 18 + ruido(i) * 26, v = on(T + i, .3, 4); linea([[x, y], [x + v - 6, y - h]], c, 4); linea([[x + 6, y], [x + v + 12, y - h * .8]], c, 4); } };
const piedras = y => { for (let i = 0; i < 9; i++) ovalo(-280 + i * 215 + ruido(i) * 90, y + ruido(i + 4) * 200, 22 + ruido(i + 8) * 22, 12 + ruido(i) * 8, { f: A.piso2, w: 3 }); };
const casita = (x, y, w, h, c, techo = '#9C4A32', dos = false) => {
  caja4(x, y - h, w, h, { f: c, w: 4 }); forma([[x - 16, y - h], [x + w * .5, y - h - w * .28], [x + w + 16, y - h]], { f: techo, w: 4 }); caja4(x + w * .4, y - h * .42, w * .22, h * .42, { f: '#4A3226', w: 3 });
  for (const k of dos ? [.14, .7] : [.12]) caja4(x + w * k, y - h * .78, w * .18, h * .2, { f: A.luz > .06 ? '#F4C764' : '#5B7F8A', w: 3 });
};
const balcon = (x, y, w, h, c) => {
  caja4(x, y - h, w, h, { f: c, w: 4 }); linea([[x - 8, y - h], [x + w + 8, y - h]], TINTA, 9, false); caja4(x + w * .18, y - h * .78, w * .64, h * .3, { f: '#5C3B28', w: 4 });
  for (let i = 1; i < 5; i++) linea([[x + w * (.18 + i * .128), y - h * .78], [x + w * (.18 + i * .128), y - h * .48]], TINTA, 2.5, false);
  forma([[x + w * .36, y], [x + w * .36, y - h * .28], [x + w * .5, y - h * .35], [x + w * .64, y - h * .28], [x + w * .64, y]], { f: '#4A3226', w: 4 });
};
const bruma = () => { const z = g.createLinearGradient(0, 700, 0, 1000); z.addColorStop(0, A.cielo[0] + '00'); z.addColorStop(1, A.cielo[0] + '48'); g.fillStyle = z; g.fillRect(-900, 700, 2900, 700); };   // aleja lo que esta detras
const suelo = (c, y = PISO - 46) => lleno([[-800, y], [-100, y - 12], [300, y + 4], [900, y - 10], [1900, y]], c, TINTA);
const aroSuelo = () => { const z = g.createRadialGradient(0, 0, 10, 0, 0, 680); z.addColorStop(0, '#000'); z.addColorStop(1, '#0000'); return z; };
const LUGAR = {
  mar: () => [[.1, () => { astro(); nube(60, 560, 1); nube(-300, 700, .8); cerros(3, 1120, 170, 10, A.lejos); }], [.5, () => lleno(onda(1110, 5, 60, .6), A.mar, TINTA, 4)],
    [1, () => alfa(.45, () => { for (let i = 0; i < 12; i++) { const x = (ruido(i) * 1500 + T * 12) % 1600 - 250, y = 1180 + i * 20; linea([[x, y], [x + 40, y - 5], [x + 90, y]], TINTA, 3); } })],
    ['frente', () => { alfa(.93, () => lleno(onda(PISO + 20, 10, 60, 1.1), A.mar2, TINTA, 5)); alfa(.35, () => { for (let i = 0; i < 14; i++) { const x = ((ruido(i + 20) * 1500 - T * 22) % 1600 + 1600) % 1600 - 250, y = PISO + 80 + i * 36; linea([[x, y], [x + 60, y - 7], [x + 120, y]], TINTA, 3.5); } }); }]],
  costa: () => [[.1, () => { astro(); nube(0, 600, 1); cerros(8, 1180, 150, 8, A.lejos); }], [.45, () => lleno(onda(1180, 4, 60, .6), A.mar, TINTA, 4)], [1, () => { suelo(A.piso); piedras(PISO + 70); }]],
  desierto: () => [[.1, () => { astro(); cerros(21, 1190, 260, 7, A.lejos); }], [.5, () => cerros(5, 1260, 120, 5, A.medio)], [1, () => { suelo(A.piso); piedras(PISO + 70); }]],
  sierra: () => [[.08, () => { astro(); nube(100, 560, 1); nube(-400, 660, .7); cerros(13, 1120, 420, 9, A.lejos).forEach(([x, y], i) => { if (i % 2) forma([[x - 44, y + 60], [x, y], [x + 48, y + 60], [x + 20, y + 44], [x, y + 66], [x - 20, y + 44]], { f: '#EDE6D6', w: 3 }); }); }],
    [.45, () => { cerros(31, 1260, 230, 6, A.medio); alfa(.25, () => { for (let i = 0; i < 5; i++) linea([[-300, 1215 + i * 24], [300, 1200 + i * 26], [1500, 1222 + i * 24]], TINTA, 3); }); }], [1, () => { suelo(A.piso); pastos(PISO - 46, 18); piedras(PISO + 80); }]],
  selva: () => [[.1, () => { astro(); cerros(17, 1140, 160, 12, A.lejos); }],
    [.5, () => { for (let i = 0; i < 9; i++) { const x = -260 + i * 200 + ruido(i) * 60, h = 420 + ruido(i + 2) * 260; linea([[x, 1380], [x + 14, 1380 - h]], TELAS.marron, 22); ovalo(x + 14, 1380 - h, 130, 96, { f: i % 2 ? '#3F6B45' : '#2F5A44', w: 4 }); ovalo(x + 70, 1420 - h, 90, 66, { f: '#4B7A4C', w: 3 }); } }], [1, () => { suelo('#4C6B42'); pastos(PISO - 40, 40, '#78A05C'); }]],
  plaza: () => [[.1, () => { astro(); nube(0, 560, 1); cerros(4, 1120, 200, 8, A.lejos); }],
    [.6, () => { const C = ['#C98F5A', '#B5654A', '#D8B77A', '#8FA69A', '#C07F6E']; for (let i = 0; i < 6; i++) balcon(-380 + i * 310, 1350, 296, 380 + ruido(i) * 100, C[i % 5]); con(540, 1350, 0, 1, () => OBJ.iglesia.d({})); bruma(); }],
    [1, () => { suelo(A.piso); alfa(.25, () => { for (let i = 0; i < 7; i++) linea([[-700, PISO + 20 + i * 62], [1800, PISO + 20 + i * 62]], TINTA, 3, false); }); }]],
  ciudad: () => [[.1, () => { astro(); nube(0, 560, 1); cerros(9, 1150, 180, 9, A.lejos); }],
    [.5, () => { for (let i = 0; i < 9; i++) { const x = -360 + i * 200, h = 330 + ruido(i + 6) * 420; caja4(x, 1350 - h, 170, h, { f: i % 2 ? A.medio : A.lejos, w: 4 }); for (let a = 0; a < Math.floor(h / 78); a++) for (let b = 0; b < 3; b++) caja4(x + 22 + b * 48, 1350 - h + 26 + a * 74, 28, 36, { f: ruido(i * 40 + a * 3 + b) > .45 && A.luz > .04 ? '#F4C764' : '#54707A', l: null }); } }],
    [1, () => { suelo(A.piso2); for (let i = 0; i < 11; i++) linea([[-580 + i * 230, PISO + 170], [-460 + i * 230, PISO + 170]], TELAS.amarillo, 12, false); }]],
  barrio: () => [[.1, () => { astro(); nube(0, 560, 1); cerros(11, 1180, 320, 6, A.lejos); }],
    [.35, () => { const C = ['#C98F5A', '#B5654A', '#7FA3A0', '#D8B77A', '#A86F84']; for (let i = 0; i < 26; i++) casita(-400 + (i % 9) * 210 + (i > 8 ? 90 : 0) + (i > 17 ? 60 : 0), 1080 + Math.floor(i / 9) * 110, 120, 86, C[i % 5]); }], [1, () => { suelo(A.piso); piedras(PISO + 80); }]],
  mercado: () => [[.1, () => { astro(); nube(0, 520, 1); cerros(4, 1150, 160, 8, A.lejos); }], [.6, () => { const C = ['#B8392F', '#D9A63A', '#4E7048', '#35587A']; for (let i = 0; i < 6; i++) con(-300 + i * 340, 1360, 0, .95, () => OBJ.puesto.d({ color: C[i % 4] })); bruma(); }], [1, () => suelo(A.piso)]],
  sala: () => [[1, () => {
    g.fillStyle = A === HORAS.dia ? '#D9C7A0' : A === HORAS.noche ? '#2A3038' : '#5A4348'; g.fillRect(-900, -900, 2900, 3600); alfa(.14, () => { for (let i = 0; i < 18; i++) linea([[-820 + i * 150, -300], [-820 + i * 150, PISO - 40]], TINTA, 4, false); });
    g.save(); g.beginPath(); g.rect(690, 640, 260, 320); g.clip(); g.fillStyle = A.cielo[1]; g.fillRect(690, 640, 260, 320); cerros(3, 930, 120, 8, A.lejos); ovalo(870, 730, 34, 34, { f: A.astro, w: 3 }); g.restore();
    caja4(690, 640, 260, 320, { w: 9 }); linea([[820, 640], [820, 960]], TINTA, 6, false);
    for (const [x, y, w, h] of [[120, 660, 190, 240], [-260, 700, 240, 180], [1180, 680, 200, 240]]) { caja4(x, y, w, h, { f: TELAS.marron, w: 5 }); caja4(x + 20, y + 20, w - 40, h - 40, { f: A.lejos, w: 3 }); forma([[x + 22, y + h - 22], [x + w * .4, y + h * .45], [x + w * .6, y + h * .66], [x + w * .75, y + h * .5], [x + w - 22, y + h - 22]], { f: A.medio, w: 3 }); }
    linea([[-800, PISO - 190], [1900, PISO - 190]], TINTA, 4, false); suelo(A === HORAS.dia ? '#9A744C' : '#4A382F'); }]],
  palacio: () => [[.7, () => { g.fillStyle = A === HORAS.dia ? '#CDB78C' : '#3B2F3A'; g.fillRect(-900, -900, 2900, 3600); for (let i = 0; i < 7; i++) { const x = -530 + i * 350; caja4(x - 34, 480, 68, PISO - 500, { f: A === HORAS.dia ? '#E4D5B2' : '#5A4A55', w: 4 }); caja4(x - 52, 450, 104, 36, { f: TELAS.amarillo, w: 4 }); }
    for (let i = 0; i < 3; i++) con(-155 + i * 700, 560, 0, 1, () => forma([[-60, 0], [60, 0], [60, 330 + on(T + i, .2, 6)], [0, 280], [-60, 330 + on(T + i, .2, 6)]], { f: TELAS.rojo, w: 4 })); }], [1, () => { suelo('#6B3B33'); forma([[200, PISO - 40], [880, PISO - 40], [1180, 2500], [-100, 2500]], { f: TELAS.rojo, w: 5 }); }]],
  campo: () => [[.1, () => { astro(); nube(0, 560, 1); cerros(6, 1180, 220, 7, A.lejos); }],
    [.5, () => { cerros(12, 1290, 110, 5, A.medio); for (let i = 0; i < 5; i++) alfa(.28, () => { for (let j = 0; j < 3; j++) ovalo(-200 + i * 330 + j * 34 + on(T + i, .1, 14), 1130 - j * 52 - on(T + i, .12, 16), 46 + j * 12, 36 + j * 9, { f: '#CFC6B6', l: null }); }); }], [1, () => { suelo(A.piso); pastos(PISO - 44, 22); piedras(PISO + 70); }]],
  aire: () => [[.1, () => { astro(800, 560); cerros(13, 1620, 260, 9, A.lejos); }], [.4, () => { for (let i = 0; i < 7; i++) { const x = 1500 - (T * (90 + i * 18) + i * 330) % 2100, y = 620 + ruido(i) * 900; alfa(.5, () => { ovalo(x, y, 130, 40, { f: '#F3EBDA', l: null }); ovalo(x + 50, y - 30, 76, 44, { f: '#F3EBDA', l: null }); }); } }]],
  vacio: () => LUGAR.estudio(),
  /* Fondo de papel sin horizonte: para mirar un objeto, un grafico o una idea sin distraer */
  estudio: () => [[1, () => { const z = g.createRadialGradient(540, 980, 120, 540, 1000, 1300); z.addColorStop(0, A.cielo[1]); z.addColorStop(1, A.cielo[0]); g.fillStyle = z; g.fillRect(-900, -900, 2900, 3800); alfa(.16, () => con(540, PISO + 14, 0, [1, .13], () => { g.fillStyle = aroSuelo(); g.fillRect(-700, -700, 1400, 1400); })); }]],
  bajo_agua: () => [[.1, () => { const z = g.createLinearGradient(0, -200, 0, 1900), N = A.luz > .1; (N ? ['#123A52', '#0A2238', '#050F1E'] : ['#6FC0C9', '#2E7C97', '#123F5E']).forEach((c, i) => z.addColorStop(i / 2, c)); g.fillStyle = z; g.fillRect(-900, -900, 2900, 3800);
      for (let i = 0; i < 6; i++) alfa(.05 + .04 * Math.sin(T * .5 + i), () => { const x = -100 + i * 230 + on(T + i, .05, 40); forma([[x, -300], [x + 90, -300], [x + 330, 1700], [x + 60, 1700]], { f: '#E8FBFF', l: null, j: 0 }); }); }],
    [.45, () => { forma([[-900, 1420], [-500, 1180], [-240, 1290], [40, 1150], [300, 1300], [640, 1200], [900, 1310], [1250, 1140], [1900, 1400], [1900, 2600], [-900, 2600]], { f: '#1F5873', l: null, c: true, j: 0 }); }],
    [1, () => { suelo('#A99A72'); for (let i = 0; i < 9; i++) { const x = -260 + i * 200 + ruido(i) * 60, h = 120 + ruido(i + 2) * 190; linea([...Array(6)].map((_, k) => [x + on(T + i * .4, .22, 22) * (k / 5) ** 2, PISO - 30 - h * k / 5]), i % 2 ? '#3F7D5B' : '#5A9468', 15); } piedras(PISO + 70); particulas(16, (i, r, c) => alfa(.5, () => ovalo(r * 1500 - 220, PISO - c * 1100, 5 + ruido(i) * 8, 5 + ruido(i) * 8, { l: '#DDF6FA', w: 2.5 })), .12); }]],
  espacio: () => [[.15, () => { const z = g.createLinearGradient(0, 0, 0, 1920); z.addColorStop(0, '#070B1A'); z.addColorStop(1, '#1B1D3A'); g.fillStyle = z; g.fillRect(-900, -900, 2900, 3800); resplandor(820, 620, 620, '#5B3F8C', .28); resplandor(180, 1400, 560, '#22587A', .25); estrellas(130); }]]
};
const CLIMA = {
  lluvia: () => alfa(.4, () => { for (let i = 0; i < 70; i++) { const x = ruido(i) * 1300 - 60, y = (ruido(i + 70) * 2000 + T * 1500) % 2000; linea([[x, y], [x - 12, y + 52]], '#CFE3EA', 3.5, false); } }),
  nieve: () => { for (let i = 0; i < 60; i++) ovalo(ruido(i) * 1200 - 40 + on(T + i, .2, 24), (ruido(i + 70) * 2000 + T * 130) % 2000, 6, 6, { f: '#F7F2E6', l: null }); },
  confeti: () => { for (let i = 0; i < 70; i++) con(ruido(i) * 1200 - 40 + on(T + i, .3, 30), (ruido(i + 70) * 2000 + T * 330) % 2000, T * 3 + i, 1, () => { g.fillStyle = ['#D0202E', '#F7F2E6', '#D9A63A'][i % 3]; g.fillRect(-9, -5, 18, 11); }); },
  ceniza: () => alfa(.6, () => { for (let i = 0; i < 50; i++) ovalo(ruido(i) * 1200 - 40 + on(T + i, .15, 40), 2000 - (ruido(i + 70) * 2000 + T * 90) % 2000, 4, 4, { f: i % 3 ? '#E9A15A' : '#CFC6B6', l: null }); })
};
