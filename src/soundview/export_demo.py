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
        <input id="motion" type="range" min="0" max="120" value="74" step="1">
      </label>
      <label>粗密
        <input id="density" type="range" min="0" max="1" value="0.55" step="0.01">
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
      tick++;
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

      for (let y = 1; y < H - 1; y++) {
        for (let x = 1; x < W - 1; x++) {
          const q = Math.max(-1, Math.min(1, p[y][x] * densityGain * 2.5));
          const shade = 18 + Math.round(Math.abs(q) * 75);
          ctx.fillStyle = q >= 0
            ? `rgb(${shade + 45},${shade + 42},${shade + 20})`
            : `rgb(${shade + 18},${shade + 46},${shade + 44})`;
          ctx.fillRect(x * sx, y * sy, sx * 1.25, sy * 1.25);
        }
      }

      for (let y = 2; y < H - 2; y++) {
        for (let x = 2; x < W - 2; x++) {
          const q = Math.abs(p[y][x]);
          if (q < 0.035) continue;
          ctx.beginPath();
          ctx.arc(x * sx, y * sy, 2 + Math.min(11, q * 10), 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(228, 179, 99, ${Math.min(0.7, q * 0.75)})`;
          ctx.stroke();
        }
      }

      ctx.lineWidth = 1;
      for (let y = 5; y < H - 5; y += 5) {
        ctx.beginPath();
        for (let x = 5; x < W - 5; x += 5) {
          const px = x * sx + ux[y][x] * motionGain * sx;
          const py = y * sy + uy[y][x] * motionGain * sy;
          if (x === 5) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = `rgba(142, 212, 189, ${0.15 + springGain * 0.55})`;
        ctx.stroke();
      }

      for (let y = 5; y < H - 5; y += 5) {
        for (let x = 5; x < W - 5; x += 5) {
          const px = x * sx + ux[y][x] * motionGain * sx;
          const py = y * sy + uy[y][x] * motionGain * sy;
          const mag = Math.hypot(ux[y][x], uy[y][x]);
          ctx.beginPath();
          ctx.arc(px, py, 1.9 + Math.min(4, mag * 130), 0, Math.PI * 2);
          ctx.fillStyle = "#f2f0e9";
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
      [p, ux, uy, np, nux, nuy].forEach(clearField);
      tick = 0;
    });
    frame();
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
