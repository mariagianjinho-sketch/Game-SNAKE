import io
import math
import struct
import wave
from typing import Tuple

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Cobrinha na Horta",
    page_icon="🍓",
    layout="centered",
)

BOARD_W = 480
BOARD_H = 360


def build_tone_wav_base64(start_hz: float, end_hz: float, duration: float) -> str:
    import base64

    sample_rate = 22050
    total = max(1, int(sample_rate * duration))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        frames = bytearray()
        for i in range(total):
            t = i / sample_rate
            p = i / max(1, total - 1)
            freq = start_hz + (end_hz - start_hz) * p
            env = (1.0 - p) ** 1.4
            sample = int(max(-1.0, min(1.0, math.sin(2.0 * math.pi * freq * t) * env * 0.4)) * 32767)
            frames.extend(struct.pack("<h", sample))
        wav_file.writeframes(bytes(frames))
    return base64.b64encode(buf.getvalue()).decode("ascii")


@st.cache_data
def get_all_sfx() -> Tuple[str, str, str]:
    fruit_wav = build_tone_wav_base64(520.0, 820.0, 0.13)
    insect_wav = build_tone_wav_base64(680.0, 1040.0, 0.16)
    gameover_wav = build_tone_wav_base64(320.0, 130.0, 0.40)
    return fruit_wav, insect_wav, gameover_wav


if "history_df" not in st.session_state:
    st.session_state.history_df = pd.DataFrame(
        columns=["Pontuação", "Frutas", "Insetos", "Velocidade final"]
    )

st.title("🍓 Cobrinha na Horta")
st.caption("Toque ou arraste o dedo na tela (ou mova o mouse) para guiar a cobrinha. Fruta = +1 pt (acelera) | Inseto = +0,5 pt.")

fruit_b64, insect_b64, gameover_b64 = get_all_sfx()

game_html = f"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<style>
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{
    margin: 0;
    padding: 4px;
    font-family: system-ui, -apple-system, sans-serif;
    background: transparent;
    color: #1f2937;
  }}
  .hud {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
    margin-bottom: 8px;
  }}
  .card {{
    background: #f3f7ef;
    border: 1px solid #c7d9b7;
    border-radius: 10px;
    padding: 6px 8px;
    text-align: center;
  }}
  .card .lbl {{ font-size: 11px; color: #4b6338; display: block; }}
  .card .val {{ font-size: 16px; font-weight: 700; color: #1e3312; }}
  .controls {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
  }}
  button.btn {{
    border: none;
    border-radius: 10px;
    padding: 9px 14px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    touch-action: manipulation;
  }}
  .btn-sound {{ background: #e2ecd9; color: #1e3312; }}
  .btn-restart {{ background: #2e7d32; color: #ffffff; }}
  .stage-wrap {{
    position: relative;
    width: 100%;
    max-width: {BOARD_W}px;
    margin: 0 auto;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 8px 20px rgba(0,0,0,0.18);
    touch-action: none;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: auto;
    touch-action: none;
  }}
  .overlay {{
    display: none;
    position: absolute;
    inset: 0;
    background: rgba(18, 28, 14, 0.78);
    color: #fff;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 16px;
    gap: 10px;
  }}
  .overlay.show {{ display: flex; }}
  .overlay h2 {{ margin: 0; font-size: 24px; }}
  .overlay p {{ margin: 0; font-size: 15px; opacity: 0.92; }}
  .hint {{
    text-align: center;
    font-size: 12px;
    color: #4b5563;
    margin-top: 6px;
  }}
</style>
</head>
<body>
  <div class="hud">
    <div class="card"><span class="lbl">Placar</span><span class="val" id="hud-score">0.0</span></div>
    <div class="card"><span class="lbl">Frutas</span><span class="val" id="hud-fruits">0</span></div>
    <div class="card"><span class="lbl">Insetos</span><span class="val" id="hud-insects">0</span></div>
    <div class="card"><span class="lbl">Velocidade</span><span class="val" id="hud-speed">1.0x</span></div>
  </div>

  <div class="controls">
    <button class="btn btn-sound" id="btn-sound" type="button">🔊 Som: Ligado</button>
    <button class="btn btn-restart" id="btn-top-restart" type="button">🔄 Reiniciar</button>
  </div>

  <div class="stage-wrap">
    <canvas id="game" width="{BOARD_W}" height="{BOARD_H}"></canvas>
    <div class="overlay" id="gameover-box">
      <h2>Fim do Jogo</h2>
      <p id="gameover-reason">A cobrinha colidiu com o próprio corpo!</p>
      <p id="gameover-score">Pontuação final: 0.0</p>
      <button class="btn btn-restart" id="btn-overlay-restart" type="button">▶️ Reiniciar Partida</button>
    </div>
  </div>

  <div class="hint" id="status-hint">Toque ou mova o dedo/mouse sobre a horta para escolher o sentido.</div>

<script>
(() => {{
  const COLS = 20;
  const ROWS = 15;
  const CELL = {BOARD_W} / COLS; // 24px

  const INITIAL_INTERVAL = 250; // ms por passo (pequena no início)
  const MIN_INTERVAL = 70;
  const SPEED_STEP = 9;

  const FRUITS = [
    {{ name: "Morango", body: "#e11d48", leaf: "#65a30d", pts: 1.0 }},
    {{ name: "Maçã", body: "#dc2626", leaf: "#4d7c0f", pts: 1.0 }},
    {{ name: "Laranja", body: "#f97316", leaf: "#16a34a", pts: 1.0 }},
    {{ name: "Mirtilo", body: "#2563eb", leaf: "#818cf8", pts: 1.0 }},
    {{ name: "Pêssego", body: "#fb923c", leaf: "#e11d48", pts: 1.0 }},
  ];

  const DIRS = {{
    UP: {{ x: 0, y: -1 }},
    DOWN: {{ x: 0, y: 1 }},
    LEFT: {{ x: -1, y: 0 }},
    RIGHT: {{ x: 1, y: 0 }},
  }};
  const OPP = {{ UP: "DOWN", DOWN: "UP", LEFT: "RIGHT", RIGHT: "LEFT" }};

  const sfx = {{
    fruit: new Audio("data:audio/wav;base64,{fruit_b64}"),
    insect: new Audio("data:audio/wav;base64,{insect_b64}"),
    gameover: new Audio("data:audio/wav;base64,{gameover_b64}"),
  }};

  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");

  const elScore = document.getElementById("hud-score");
  const elFruits = document.getElementById("hud-fruits");
  const elInsects = document.getElementById("hud-insects");
  const elSpeed = document.getElementById("hud-speed");
  const elHint = document.getElementById("status-hint");
  const overlay = document.getElementById("gameover-box");
  const elGoScore = document.getElementById("gameover-score");
  const btnSound = document.getElementById("btn-sound");

  let soundEnabled = true;
  let snake = [];
  let dir = "RIGHT";
  let pendingGrowth = 0;
  let score = 0;
  let fruitsEaten = 0;
  let insectsEaten = 0;
  let stepInterval = INITIAL_INTERVAL;
  let lastStepAt = 0;
  let fruit = null;
  let insect = null;
  let insectTimer = 0;
  let gameOver = false;
  let pointerPos = null;

  function playSound(key) {{
    if (!soundEnabled || !sfx[key]) return;
    try {{
      sfx[key].currentTime = 0;
      sfx[key].play().catch(() => {{}});
    }} catch (_) {{}}
  }}

  function freeCells(extra) {{
    const occ = new Set(snake.map(p => `${{p.x}},${{p.y}}`));
    if (extra) occ.add(`${{extra.x}},${{extra.y}}`);
    const out = [];
    for (let y = 0; y < ROWS; y++) {{
      for (let x = 0; x < COLS; x++) {{
        if (!occ.has(`${{x}},${{y}}`)) out.push({{ x, y }});
      }}
    }}
    return out;
  }}

  function spawnFruit() {{
    const cells = freeCells(insect);
    const pos = cells.length ? cells[Math.floor(Math.random() * cells.length)] : {{ x: 0, y: 0 }};
    const kind = FRUITS[Math.floor(Math.random() * FRUITS.length)];
    return {{ x: pos.x, y: pos.y, kind }};
  }}

  function spawnInsect() {{
    const cells = freeCells(fruit);
    if (!cells.length) return null;
    const pos = cells[Math.floor(Math.random() * cells.length)];
    return {{ x: pos.x, y: pos.y, born: performance.now(), ttl: 12000 }};
  }}

  function resetGame() {{
    const cx = Math.floor(COLS / 2);
    const cy = Math.floor(ROWS / 2);
    snake = [
      {{ x: cx, y: cy }},
      {{ x: cx - 1, y: cy }},
      {{ x: cx - 2, y: cy }},
    ];
    dir = "RIGHT";
    pendingGrowth = 0;
    score = 0;
    fruitsEaten = 0;
    insectsEaten = 0;
    stepInterval = INITIAL_INTERVAL;
    lastStepAt = performance.now();
    fruit = spawnFruit();
    insect = null;
    gameOver = false;
    pointerPos = null;
    overlay.classList.remove("show");
    updateHud();
  }}

  function updateHud() {{
    elScore.textContent = score.toFixed(1);
    elFruits.textContent = String(fruitsEaten);
    elInsects.textContent = String(insectsEaten);
    const mult = (INITIAL_INTERVAL / stepInterval).toFixed(1);
    elSpeed.textContent = `${{mult}}x`;
  }}

  function steerFromClient(clientX, clientY) {{
    if (gameOver || !snake.length) return;
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const px = ((clientX - rect.left) / rect.width) * canvas.width;
    const py = ((clientY - rect.top) / rect.height) * canvas.height;
    pointerPos = {{ x: px, y: py }};

    const head = snake[0];
    const hx = (head.x + 0.5) * CELL;
    const hy = (head.y + 0.5) * CELL;
    const dx = px - hx;
    const dy = py - hy;

    if (Math.hypot(dx, dy) < CELL * 0.45) return;

    let desired = dir;
    if (Math.abs(dx) > Math.abs(dy)) {{
      desired = dx > 0 ? "RIGHT" : "LEFT";
    }} else {{
      desired = dy > 0 ? "DOWN" : "UP";
    }}

    if (desired !== dir && desired !== OPP[dir]) {{
      dir = desired;
      const ptLabel = {{ UP: "Cima", DOWN: "Baixo", LEFT: "Esquerda", RIGHT: "Direita" }}[dir];
      elHint.textContent = `Sentido: ${{ptLabel}} — continue tocando ou movendo para guiar.`;
    }}
  }}

  function step(now) {{
    if (gameOver) return;

    if (insect && (now - insect.born) > insect.ttl) {{
      insect = null;
    }}
    if (!insect && Math.random() < 0.12) {{
      insect = spawnInsect();
    }}

    const d = DIRS[dir];
    const head = snake[0];
    // Tela aberta sem obstáculos: atravessa bordas para o lado oposto
    const newHead = {{
      x: (head.x + d.x + COLS) % COLS,
      y: (head.y + d.y + ROWS) % ROWS,
    }};

    const ateFruit = fruit && newHead.x === fruit.x && newHead.y === fruit.y;
    const ateInsect = insect && newHead.x === insect.x && newHead.y === insect.y;
    const willGrow = pendingGrowth > 0 || ateFruit || ateInsect;

    const bodyCheck = willGrow ? snake : snake.slice(0, -1);
    const hitSelf = bodyCheck.some(seg => seg.x === newHead.x && seg.y === newHead.y);
    if (hitSelf) {{
      gameOver = true;
      elGoScore.textContent = `Pontuação final: ${{score.toFixed(1)}}`;
      overlay.classList.add("show");
      playSound("gameover");
      return;
    }}

    const nextSnake = [newHead, ...snake];
    if (pendingGrowth > 0) {{
      pendingGrowth -= 1;
    }} else if (!ateFruit && !ateInsect) {{
      nextSnake.pop();
    }}
    snake = nextSnake;

    if (ateFruit) {{
      score = Math.round((score + fruit.kind.pts) * 10) / 10;
      fruitsEaten += 1;
      pendingGrowth += 1;
      stepInterval = Math.max(MIN_INTERVAL, stepInterval - SPEED_STEP);
      fruit = spawnFruit();
      playSound("fruit");
      updateHud();
    }}

    if (ateInsect) {{
      score = Math.round((score + 0.5) * 10) / 10;
      insectsEaten += 1;
      pendingGrowth += 1;
      insect = null;
      playSound("insect");
      updateHud();
    }}
  }}

  function drawGarden() {{
    for (let y = 0; y < ROWS; y++) {{
      for (let x = 0; x < COLS; x++) {{
        const px = x * CELL;
        const py = y * CELL;
        if (y % 3 === 0) {{
          ctx.fillStyle = (x + y) % 2 === 0 ? "#4c9a40" : "#428b37";
        }} else {{
          ctx.fillStyle = (x + y) % 2 === 0 ? "#7a5333" : "#6d482b";
        }}
        ctx.fillRect(px, py, CELL, CELL);

        if (y % 3 === 0) {{
          ctx.strokeStyle = "#67b858";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.moveTo(px + 6, py + CELL - 4);
          ctx.lineTo(px + 8, py + CELL - 11);
          ctx.stroke();
        }} else {{
          ctx.fillStyle = "#5a3920";
          ctx.beginPath();
          ctx.arc(px + 6, py + 6, 1.8, 0, Math.PI * 2);
          ctx.fill();
        }}
      }}
    }}

    ctx.strokeStyle = "#4d7c2c";
    ctx.lineWidth = 4;
    ctx.strokeRect(2, 2, canvas.width - 4, canvas.height - 4);

    // Guia visual sutil do ponteiro/toque
    if (pointerPos && !gameOver) {{
      ctx.save();
      ctx.strokeStyle = "rgba(255, 255, 255, 0.55)";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(pointerPos.x, pointerPos.y, 9, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }}

    // Fruta (+1 pt)
    if (fruit) {{
      const cx = (fruit.x + 0.5) * CELL;
      const cy = (fruit.y + 0.5) * CELL;
      ctx.fillStyle = fruit.kind.body;
      ctx.beginPath();
      ctx.arc(cx, cy + 1.5, CELL * 0.36, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = fruit.kind.leaf;
      ctx.beginPath();
      ctx.ellipse(cx + 3, cy - CELL * 0.32, 5, 2.8, -0.4, 0, Math.PI * 2);
      ctx.fill();
    }}

    // Inseto (+0.5 pt)
    if (insect) {{
      const cx = (insect.x + 0.5) * CELL;
      const cy = (insect.y + 0.5) * CELL;
      ctx.fillStyle = "#dc2626";
      ctx.beginPath();
      ctx.arc(cx, cy + 1, CELL * 0.32, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#111827";
      ctx.beginPath();
      ctx.arc(cx, cy - CELL * 0.25, 3.5, 0, Math.PI * 2);
      ctx.arc(cx - 3, cy + 1, 1.6, 0, Math.PI * 2);
      ctx.arc(cx + 3, cy + 2.5, 1.6, 0, Math.PI * 2);
      ctx.fill();
    }}

    // Cobrinha
    snake.forEach((seg, idx) => {{
      const cx = (seg.x + 0.5) * CELL;
      const cy = (seg.y + 0.5) * CELL;
      const r = idx === 0 ? CELL * 0.42 : CELL * 0.36;
      ctx.fillStyle = idx === 0 ? "#16a34a" : "#22c55e";
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#14532d";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      if (idx === 0) {{
        const d = DIRS[dir];
        const ex1 = cx + d.y * 4 + d.x * 3;
        const ey1 = cy - d.x * 4 + d.y * 3;
        const ex2 = cx - d.y * 4 + d.x * 3;
        const ey2 = cy + d.x * 4 + d.y * 3;
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(ex1, ey1, 2.5, 0, Math.PI * 2);
        ctx.arc(ex2, ey2, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }}
    }});
  }}

  function loop(now) {{
    if (!lastStepAt) lastStepAt = now;
    if (!gameOver && (now - lastStepAt) >= stepInterval) {{
      lastStepAt = now;
      step(now);
    }}
    drawGarden();
    requestAnimationFrame(loop);
  }}

  // Eventos Touch (celular) e Mouse (desktop)
  canvas.addEventListener("touchstart", (e) => {{
    if (e.touches && e.touches.length > 0) {{
      e.preventDefault();
      steerFromClient(e.touches[0].clientX, e.touches[0].clientY);
    }}
  }}, {{ passive: false }});

  canvas.addEventListener("touchmove", (e) => {{
    if (e.touches && e.touches.length > 0) {{
      e.preventDefault();
      steerFromClient(e.touches[0].clientX, e.touches[0].clientY);
    }}
  }}, {{ passive: false }});

  canvas.addEventListener("pointermove", (e) => {{
    if (e.pointerType === "mouse") {{
      steerFromClient(e.clientX, e.clientY);
    }}
  }}, {{ passive: true }});

  canvas.addEventListener("pointerdown", (e) => {{
    if (e.pointerType === "mouse") {{
      steerFromClient(e.clientX, e.clientY);
    }}
  }}, {{ passive: true }});

  btnSound.addEventListener("click", () => {{
    soundEnabled = !soundEnabled;
    btnSound.textContent = soundEnabled ? "🔊 Som: Ligado" : "🔇 Som: Mudo";
  }});

  document.getElementById("btn-top-restart").addEventListener("click", resetGame);
  document.getElementById("btn-overlay-restart").addEventListener("click", resetGame);

  resetGame();
  requestAnimationFrame(loop);
}})();
</script>
</body>
</html>
"""

components.html(game_html, height=520, scrolling=False)

with st.expander("📊 Tabela de referência da sessão (pandas)"):
    st.dataframe(st.session_state.history_df, use_container_width=True, hide_index=True)
