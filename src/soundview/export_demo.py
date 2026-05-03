"""Write the browser demo to public/index.html."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"


def main() -> None:
    PUBLIC.mkdir(exist_ok=True)
    (PUBLIC / "index.html").write_text(_html(), encoding="utf-8")
    print(PUBLIC / "index.html")


def _html() -> str:
    return """<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>soundview</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #101114;
      --panel: #191c20;
      --ink: #f2f0e9;
      --muted: #aeb7b0;
      --line: #3b403f;
      --accent: #8ed4bd;
      --warm: #e4b363;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--ink);
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    main {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 300px;
      min-height: 100vh;
    }
    .stage {
      min-width: 0;
      display: grid;
      place-items: center;
      padding: 24px;
    }
    canvas {
      width: min(100%, 1100px);
      aspect-ratio: 3 / 2;
      border: 1px solid var(--line);
      background: #0d0f10;
    }
    aside {
      border-left: 1px solid var(--line);
      background: var(--panel);
      padding: 20px;
    }
    h1 {
      margin: 0 0 18px;
      font-size: 22px;
      letter-spacing: 0;
    }
    label {
      display: grid;
      gap: 8px;
      margin: 16px 0;
      color: var(--muted);
      font-size: 13px;
    }
    input[type="range"] { width: 100%; accent-color: var(--accent); }
    .buttons {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 18px;
    }
    button {
      border: 1px solid var(--line);
      background: #22272b;
      color: var(--ink);
      padding: 10px 12px;
      border-radius: 6px;
      cursor: pointer;
    }
    button:hover { border-color: var(--accent); }
    .readout {
      margin-top: 18px;
      padding-top: 14px;
      border-top: 1px solid var(--line);
      color: var(--muted);
      font-size: 13px;
      line-height: 1.6;
    }
    @media (max-width: 820px) {
      main { grid-template-columns: 1fr; }
      aside { border-left: 0; border-top: 1px solid var(--line); }
      .stage { padding: 12px; }
    }
  </style>
</head>
<body>
  <main>
    <section class="stage">
      <canvas id="view" width="960" height="640" aria-label="2D acoustic medium motion"></canvas>
    </section>
    <aside>
      <h1>soundview</h1>
      <label>駆動
        <input id="drive" type="range" min="0" max="1" value="0.7" step="0.01">
      </label>
      <label>粒子変位
        <input id="motion" type="range" min="0" max="120" value="42" step="1">
      </label>
      <label>粗密
        <input id="density" type="range" min="0" max="1" value="0.45" step="0.01">
      </label>
      <label>ばね表示
        <input id="springs" type="range" min="0" max="1" value="0.72" step="0.01">
      </label>
      <div class="buttons">
        <button id="pulse">Pulse</button>
        <button id="reset">Reset</button>
      </div>
      <div class="readout" id="readout"></div>
    </aside>
  </main>
  <script>
    const canvas = document.getElementById("view");
    const ctx = canvas.getContext("2d");
    const W = 112, H = 74;
    const dx = 1, dt = 0.0018, c = 230, rho = 1;
    const bulk = rho * c * c;
    const edge = 7;
    const p = field(), ux = field(), uy = field();
    const np = field(), nux = field(), nuy = field();
    const ox = field(), oy = field();
    let tick = 0;
    let runningPulse = 54;

    function field() {
      return Array.from({ length: H }, () => new Float32Array(W));
    }

    function clearField(a) {
      for (const row of a) row.fill(0);
    }

    function step() {
      for (let y = 1; y < H - 1; y++) {
        for (let x = 1; x < W - 1; x++) {
          const dpdx = (p[y][x + 1] - p[y][x - 1]) / (2 * dx);
          const dpdy = (p[y + 1][x] - p[y - 1][x]) / (2 * dx);
          nux[y][x] = ux[y][x] - (dt / rho) * dpdx;
          nuy[y][x] = uy[y][x] - (dt / rho) * dpdy;
        }
      }
      for (let y = 1; y < H - 1; y++) {
        for (let x = 1; x < W - 1; x++) {
          const dudx = (nux[y][x + 1] - nux[y][x - 1]) / (2 * dx);
          const dudy = (nuy[y + 1][x] - nuy[y - 1][x]) / (2 * dx);
          np[y][x] = p[y][x] - dt * bulk * (dudx + dudy);
        }
      }
      const cx = Math.floor(W * 0.31), cy = Math.floor(H * 0.5) + 1;
      const drive = Number(document.getElementById("drive").value);
      if (runningPulse > 0) {
        const z = (36 - runningPulse) / 10;
        np[cy][cx] += drive * 1.35 * Math.exp(-z * z);
        runningPulse--;
      } else {
        np[cy][cx] += Math.sin(tick * 0.055) * drive * 0.12;
      }
      dampEdges();
      copy(np, p); copy(nux, ux); copy(nuy, uy);
      updateDisplayMedium();
      tick++;
    }

    function updateDisplayMedium() {
      for (let y = 1; y < H - 1; y++) {
        for (let x = 1; x < W - 1; x++) {
          ox[y][x] = clamp(ox[y][x] * 0.95 + ux[y][x] * 4.2, -0.18, 0.18);
          oy[y][x] = clamp(oy[y][x] * 0.95 + uy[y][x] * 4.2, -0.18, 0.18);
        }
      }
    }

    function clamp(value, lo, hi) {
      return Math.max(lo, Math.min(hi, value));
    }

    function dampEdges() {
      for (let y = 0; y < H; y++) {
        for (let x = 0; x < W; x++) {
          const d = Math.min(x, y, W - 1 - x, H - 1 - y);
          if (d >= edge) continue;
          const f = Math.pow(0.984, edge - d);
          np[y][x] *= f; nux[y][x] *= f; nuy[y][x] *= f;
        }
      }
    }

    function copy(from, to) {
      for (let y = 0; y < H; y++) to[y].set(from[y]);
    }

    function render() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const sx = canvas.width / W;
      const sy = canvas.height / H;
      const densityGain = Number(document.getElementById("density").value);
      const motionGain = Number(document.getElementById("motion").value);
      const springGain = Number(document.getElementById("springs").value);

      const medium = [];
      for (let y = 5; y < H - 5; y += 5) {
        const row = [];
        for (let x = 5; x < W - 5; x += 5) {
          row.push({
            gx: x,
            gy: y,
            x: x * sx + ox[y][x] * motionGain * sx,
            y: y * sy + oy[y][x] * motionGain * sy,
            p: p[y][x],
            ux: ux[y][x],
            uy: uy[y][x]
          });
        }
        medium.push(row);
      }

      for (let y = 1; y < H - 1; y++) {
        for (let x = 1; x < W - 1; x++) {
          const q = Math.max(-1, Math.min(1, p[y][x] * densityGain * 1.2));
          if (Math.abs(q) < 0.01) continue;
          const shade = 28 + Math.round(Math.abs(q) * 54);
          ctx.fillStyle = q >= 0
            ? `rgba(${shade + 42},${shade + 35},${shade + 12},0.22)`
            : `rgba(${shade + 14},${shade + 42},${shade + 40},0.20)`;
          ctx.fillRect(x * sx, y * sy, sx * 1.1, sy * 1.1);
        }
      }

      for (let y = 2; y < H - 2; y += 2) {
        for (let x = 2; x < W - 2; x += 2) {
          const q = Math.abs(p[y][x]);
          if (q < 0.055) continue;
          ctx.beginPath();
          ctx.arc(x * sx, y * sy, 2 + Math.min(11, q * 10), 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(228, 179, 99, ${Math.min(0.42, q * 0.55)})`;
          ctx.stroke();
        }
      }

      function spring(a, b, rest, axisWeight) {
        const length = Math.hypot(b.x - a.x, b.y - a.y);
        const strain = Math.max(-1, Math.min(1, (length - rest) / rest * 7));
        const compression = Math.max(0, -strain);
        const stretch = Math.max(0, strain);
        ctx.lineWidth = 1 + springGain * (compression * 4.5 + stretch * 1.5);
        ctx.strokeStyle = compression > stretch
          ? `rgba(242, 240, 233, ${0.22 + compression * 0.65 * axisWeight})`
          : `rgba(142, 212, 189, ${0.18 + stretch * 0.55 * axisWeight})`;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }

      for (let row = 0; row < medium.length; row++) {
        for (let col = 0; col < medium[row].length; col++) {
          const point = medium[row][col];
          if (col < medium[row].length - 1) {
            spring(point, medium[row][col + 1], 5 * sx, 1);
          }
          if (row < medium.length - 1) {
            spring(point, medium[row + 1][col], 5 * sy, 0.72);
          }
        }
      }

      for (const row of medium) {
        for (const point of row) {
          const mag = Math.hypot(point.ux, point.uy);
          const compression = Math.max(0, point.p);
          ctx.beginPath();
          ctx.arc(point.x, point.y, 1.8 + Math.min(5, mag * 150) + compression * 1.2, 0, Math.PI * 2);
          ctx.fillStyle = compression > 0.08 ? "#f2f0e9" : "#cbd9d1";
          ctx.fill();
        }
      }

      document.getElementById("readout").textContent =
        `p/u time-domain solver · tick ${tick} · grid ${W} x ${H}`;
    }

    function frame() {
      for (let i = 0; i < 3; i++) step();
      render();
      requestAnimationFrame(frame);
    }

    document.getElementById("pulse").addEventListener("click", () => runningPulse = 36);
    document.getElementById("reset").addEventListener("click", () => {
      [p, ux, uy, np, nux, nuy, ox, oy].forEach(clearField);
      tick = 0;
    });
    frame();
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
