import { voltage } from './field-renderer';

type Point = [number, number];
const cache = new WeakMap<Uint16Array, Point[][]>();

// Integrate along -grad(V). Coordinates start in half-micron display grid units.
// Trace from both high-potential surfaces when the middle metal is floating.
export function linesFor(grid: Uint16Array, gap: number, mode: string) {
  const prior = cache.get(grid);
  if (prior) return prior;
  const lines: Point[][] = [];
  function inside(x: number, y: number) {
    return (
      Math.abs(y - 60) <= 10 &&
      (Math.abs(Math.abs(x - 100) - gap - 10) <= 10 || (mode !== 'bare' && Math.abs(x - 100) <= 4))
    );
  }
  function seed(x: number, y: number) {
    const path: Point[] = [];
    for (let i = 0; i < 680; i++) {
      path.push([(x - 100) / 2, (y - 60) / 2]);
      if (x <= 0 || x >= 200 || y <= 0 || y >= 120 || inside(x, y)) break;
      const dx = voltage(grid, x - 0.4, y) - voltage(grid, x + 0.4, y),
        dy = voltage(grid, x, y - 0.4) - voltage(grid, x, y + 0.4);
      const len = Math.hypot(dx, dy);
      if (len < 1e-7) break;
      x += (0.32 * dx) / len;
      y += (0.32 * dy) / len;
    }
    if (path.length > 3) lines.push(path);
  }
  const cx = 90 - gap;
  for (let i = -4; i <= 4; i++) {
    const v = 9.6 * Math.sin(i * 0.34);
    seed(cx + v, 70.15);
    seed(cx + v, 49.85);
    seed(cx + 10.15, 60 + v);
    seed(cx - 10.15, 60 + v);
    if (mode === 'float') seed(104.15, 60 + v);
  }
  if (mode === 'float')
    for (let i = 0; i < 3; i++) {
      seed(101 + i * 1.35, 70.15);
      seed(101 + i * 1.35, 49.85);
    }
  cache.set(grid, lines);
  return lines;
}

export function cutaway(
  c: CanvasRenderingContext2D,
  grid: Uint16Array,
  gap: number,
  mode: string,
  angle: number,
  tilt: number,
) {
  const w = c.canvas.width,
    h = c.canvas.height;
  const big = c.canvas.clientWidth < 530;
  const sc = Math.min(w / 68, h / 46),
    co = Math.cos(angle),
    si = Math.sin(angle),
    up = Math.sin(tilt),
    cv = Math.cos(tilt);
  const depth = 37;
  // Orthographic camera, micrometres. Z runs along each track, Y is up.
  const project = (x: number, y: number, z = 0): Point => [
    w * 0.5 + sc * (co * x + si * (z - 8)),
    h * 0.56 + sc * (up * (si * x - co * z) - cv * y),
  ];
  function path(points: Point[]) {
    c.beginPath();
    c.moveTo(...points[0]);
    for (let j = 1; j < points.length; j++) c.lineTo(...points[j]);
  }
  function stroke(pts: Point[], color: string, width = 1) {
    path(pts);
    c.strokeStyle = color;
    c.lineWidth = width;
    c.stroke();
  }
  function face(pts: Point[], colors: string[], axis = 1) {
    const g = c.createLinearGradient(...pts[0], ...pts[axis]);
    colors.forEach((s, i) => g.addColorStop(i / (colors.length - 1), s));
    path(pts);
    c.closePath();
    c.fillStyle = g;
    c.fill();
    c.strokeStyle = colors[0];
    c.lineWidth = 1.1;
    c.stroke();
  }
  const grad = c.createRadialGradient(w * 0.5, h * 0.42, 0, w * 0.5, h * 0.52, w * 0.62);
  grad.addColorStop(0, '#254745');
  grad.addColorStop(0.62, '#112627');
  grad.addColorStop(1, '#081819');
  c.fillStyle = grad;
  c.fillRect(0, 0, w, h);
  c.save();
  for (let j = -90; j <= 90; j += 5) {
    const tint = j % 10 ? '#90b9ad12' : '#98c4bb22';
    stroke([project(j, -10, -70), project(j, -10, 110)], tint);
    stroke([project(-110, -10, j), project(110, -10, j)], tint);
  }
  // Insulating substrate, shown cut open at the field slice.
  const plate = (y: number) => [
    project(-30, y),
    project(30, y),
    project(30, y, depth),
    project(-30, y, depth),
  ];
  face(plate(-7), ['#9adfdf66', '#44757530', '#6e9a9b62'], 2);
  face(
    [project(-30, -7), project(30, -7), project(30, -9), project(-30, -9)],
    ['#a4ded577', '#4d858448', '#6799916b'],
    3,
  );
  for (const s of [-1, 1]) {
    for (let i = 0; i < 3; i++) {
      const y = -7 - i;
      stroke([project(-30, y), project(30, y)], '#b1e4d977', 1.3);
    }
    stroke([project(30 * s, -7), project(30 * s, -7, depth)], '#b3e1d560', 1.6);
  }
  const items = [
    { x: -gap / 2 - 5, r: 5, label: '1 V' },
    { x: gap / 2 + 5, r: 5, label: '0 V' },
  ];
  if (mode !== 'bare') items.push({ x: 0, r: 2, label: mode === 'float' ? 'F' : 'G' });
  for (const { x, r } of items) {
    const pts = [
      project(x - r, -7, 0),
      project(x + r + 3, -7, 0),
      project(x + r + 3, -7, depth),
      project(x - r, -7, depth),
    ];
    path(pts);
    c.fillStyle = '#0613138a';
    c.fill();
  }
  items.sort((a, b) => si * (a.x - b.x));
  for (const { x, r } of items) {
    const guard = x === 0;
    const side = x + (si > 0 ? r : -r),
      l = x - r,
      b = x + r;
    face(
      [project(side, 5), project(side, 5, depth), project(side, -5, depth), project(side, -5)],
      guard ? ['#74c4b8', '#346461', '#244c49'] : ['#e49360', '#87482c', '#552e21'],
      3,
    );
    face(
      [project(l, 5), project(b, 5), project(b, 5, depth), project(l, 5, depth)],
      guard
        ? ['#c6efe4', '#599d98', '#abedda', '#488b88']
        : ['#ffe2b9', '#e59c67', '#f9d3a8', '#c37a50', '#f6cda4'],
      2,
    );
    for (let i = 1; i < 35; i++) {
      const xx = l + (2 * r * i) / 35;
      stroke([project(xx, 5), project(xx, 5, depth)], i % 3 ? '#fff2cb18' : '#44251d1c', 0.8);
    }
    stroke([project(l, 5), project(b, 5)], '#fff4de', 2);
  }
  // The field lies in one transverse plane. Line spacing is illustrative.
  c.save();
  const fade = c.createLinearGradient(0, 0, 0, h);
  for (const [offset, alpha] of [
    [0, 0],
    [0.16, 0.46],
    [0.39, 0.83],
    [0.69, 0.88],
    [0.88, 0.48],
    [1, 0],
  ]) {
    fade.addColorStop(offset, 'rgba(188,239,227,' + alpha + ')');
  }
  c.strokeStyle = fade;
  c.lineWidth = big ? 3.1 : 1.9;
  c.shadowColor = '#0b302e';
  c.shadowBlur = 5;
  for (const line of linesFor(grid, gap, mode)) {
    c.beginPath();
    for (const [x, y] of line) c.lineTo(...project(x, y));
    c.stroke();
    const k = Math.floor(line.length * 0.38);
    if (k < 6) continue;
    const a = project(...line[k - 2]),
      b = project(...line[k]);
    const theta = Math.atan2(b[1] - a[1], b[0] - a[0]);
    c.beginPath();
    for (const sign of [-1, 1]) {
      c.moveTo(
        b[0] - sc * 0.57 * Math.cos(theta + sign * 0.52),
        b[1] - sc * 0.57 * Math.sin(theta + sign * 0.52),
      );
      c.lineTo(...b);
    }
    c.stroke();
  }
  c.restore();
  c.textAlign = 'center';
  c.textBaseline = 'middle';
  for (const { x, r, label } of items) {
    const corners = [project(x - r, 5), project(x + r, 5), project(x + r, -5), project(x - r, -5)];
    face(corners, x === 0 ? ['#b0ebe0', '#518e85', '#315951'] : ['#ffc18e', '#b3623c', '#7b3923'], 2);
    stroke(corners.concat([corners[0]]), '#ffefd9be', 2);
    c.font = '600 ' + sc * (big ? 2.45 : 1.85) + 'px system-ui';
    c.shadowColor = '#331606';
    c.shadowBlur = 8;
    c.fillStyle = '#fffbee';
    c.fillText(label, ...project(x, 0));
    c.shadowBlur = 0;
  }
  // Dimension is the edge-to-edge gap, including the guard when present.
  const [mx, my] = project(0, -13);
  c.setLineDash([6, 6]);
  for (const s of [-1, 1])
    stroke([project((s * gap) / 2, -5), project((s * gap) / 2, -13)], '#fff5dbcc', 1.7);
  c.setLineDash([]);
  stroke([project(-gap / 2, -13), project(gap / 2, -13)], '#ffdfaf', 2);
  for (const s of [-1, 1]) {
    c.beginPath();
    c.arc(...project((s * gap) / 2, -13), 4, 0, Math.PI * 2);
    c.fillStyle = '#ffdfaf';
    c.fill();
  }
  const size = sc * (big ? 2.55 : 1.55);
  c.font = '500 ' + size + 'px system-ui';
  const label = gap + ' µm',
    width = c.measureText(label).width + size;
  c.fillStyle = '#112423';
  c.fillRect(mx - width / 2, my - size * 0.65, width, size * 1.4);
  c.fillStyle = '#ffdfaf';
  c.fillText(label, mx, my);
  c.restore();
}
