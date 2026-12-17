P['propio_toma_luna'] = (o) => {
  degradado(['#0B1026', '#1B2350', '#2B2F5E']); estrellas(120, 3);
  const T0 = 540, Ty = 1120, a = o.t * .6, [mx, my, delante] = orbita(T0, Ty, 360, 110, a, '#8A90C0');
  const luna = () => esfera(mx, my, 62, '#CFCBC0', { luz: Math.atan2(Ty - my, T0 - mx) + Math.PI });
  if (!delante) luna();
  resplandor(T0, Ty, 330, '#4FA3FF', .35);
  esfera(T0, Ty, 210, '#2A64A8', { dentro: () => { forma([[-120, -60], [-30, -110], [40, -40], [-20, 40], [-90, 20]], { f: '#4C9A5B', l: null, c: true }); forma([[60, 60], [130, 20], [150, 110], [80, 140]], { f: '#4C9A5B', l: null, c: true }); } });
  if (delante) luna();
  const p = o.paso(0, 1.2); if (p > 0) rotulo('Luna', 820, 760, mx, my - 70, p);
};
