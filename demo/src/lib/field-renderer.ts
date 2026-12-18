// Each stored cross-section is a 201 x 121 sampling of the 401 x 241 solve.
// Sampling is bilinear inside this grid. Gap settings never interpolate runs.
const nx = 201,
  ny = 121;
export function voltage(v: Uint16Array, x: number, y: number) {
  x = Math.max(0, Math.min(199.999999, x));
  y = Math.max(0, Math.min(119.999999, y));
  const a = Math.floor(x),
    b = Math.floor(y),
    i = b * nx + a,
    u = x - a,
    w = y - b;
  return (
    ((1 - w) * (v[i] * (1 - u) + v[i + 1] * u) + w * (v[i + nx] * (1 - u) + v[i + nx + 1] * u)) / 65535
  );
}
const palette = [
  [9, 17, 29],
  [19, 46, 72],
  [19, 91, 114],
  [51, 148, 154],
  [167, 209, 181],
  [248, 226, 143],
  [251, 146, 84],
  [229, 75, 44],
  [255, 223, 163],
];
const colors = Array.from({ length: 1025 }, (_, i) => {
  const f = (i / 1024) * 7.999,
    j = Math.floor(f);
  return palette[j].map((v, k) => Math.round(v + (f - j) * (palette[j + 1][k] - v)));
});
const color = (v: number) => colors[Math.round(Math.max(0, Math.min(1, v)) * 1024)];
export function drawSection(
  ctx: CanvasRenderingContext2D,
  v: Uint16Array,
  gap: number,
  mode: string,
  lines: [number, number][][],
) {
  const { width: w, height: h } = ctx.canvas,
    im = ctx.createImageData(w, h);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const val = voltage(v, (x * 200) / w, 120 - (y * 120) / h);
      const c = color(val),
        i = 4 * (y * w + x);
      const contour =
        val > 0.01 && val < 0.99 && Math.abs(val * 20 - Math.round(val * 20)) < 0.019 ? 25 : 0;
      im.data[i] = c[0] + contour;
      im.data[i + 1] = c[1] + contour;
      im.data[i + 2] = c[2] + contour;
      im.data[i + 3] = 255;
    }
  ctx.putImageData(im, 0, 0);
  ctx.save();
  ctx.scale(w / 200, h / 120);
  const left = 90 - gap;
  for (const line of lines) {
    ctx.beginPath();
    line.forEach(([x, y], i) => {
      const a = 100 + 2 * x,
        b = 60 - 2 * y;
      ctx.lineTo(a, b);
      if (i > 4 && i === Math.floor(line.length * 0.38)) {
        const prev = line[i - 2],
          angle = Math.atan2(prev[1] - y, x - prev[0]);
        for (const s of [-1, 1]) {
          ctx.lineTo(a - 1.55 * Math.cos(angle + s * 0.45), b - 1.55 * Math.sin(angle + s * 0.45));
          ctx.moveTo(a, b);
        }
      }
    });
    ctx.strokeStyle = 'rgba(255,255,246,.71)';
    ctx.lineWidth = 0.22;
    ctx.stroke();
  }
  function conductor(cx: number, width: number, label: string) {
    ctx.fillStyle = '#101d2c';
    ctx.fillRect(cx - width / 2, 50, width, 20);
    ctx.strokeStyle = '#f9f7ed';
    ctx.lineWidth = 0.35;
    ctx.strokeRect(cx - width / 2, 50, width, 20);
    ctx.fillStyle = '#fff9ed';
    ctx.textAlign = 'center';
    ctx.font = 'bold 4.5px sans-serif';
    ctx.fillText(label, cx, 61.6);
  }
  conductor(left, 20, '1 V');
  conductor(110 + gap, 20, '0 V');
  if (mode !== 'bare') conductor(100, 8, mode === 'float' ? 'F' : 'G');
  ctx.restore();
}

// Back-to-front orthographic height plot. Height is potential, not device geometry.
export function drawSurface(ctx: CanvasRenderingContext2D, v: Uint16Array, angle: number) {
  const w = ctx.canvas.width,
    h = ctx.canvas.height;
  ctx.fillStyle = '#09111d';
  ctx.fillRect(0, 0, w, h);
  const c = Math.cos(angle),
    s = Math.sin(angle);
  function point(x: number, y: number) {
    const z = voltage(v, x + 100, 60 - y);
    return [w * (0.5 + (x * c - y * s) / 248), h * (0.68 + (x * s + y * c) / 367 - 0.435 * z), z];
  }
  const step = 2;
  for (let j = 0; j < 120; j += step) {
    const y = c > 0 ? j - 60 : 60 - j - step;
    for (let i = 0; i < 200; i += step) {
      const x = s > 0 ? i - 100 : 100 - i - step;
      const a = point(x, y),
        b = point(x + step, y),
        d = point(x + step, y + step),
        e = point(x, y + step);
      const col = color((a[2] + b[2] + d[2] + e[2]) / 4);
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.lineTo(d[0], d[1]);
      ctx.lineTo(e[0], e[1]);
      ctx.closePath();
      ctx.fillStyle = 'rgb(' + col.join(',') + ')';
      ctx.fill();
      ctx.strokeStyle = ctx.fillStyle;
      ctx.lineWidth = 1.1;
      ctx.stroke();
      ctx.strokeStyle = 'rgba(202,243,233,.34)';
      ctx.lineWidth = 0.68;
      ctx.stroke();
    }
  }
}
