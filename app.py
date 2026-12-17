import base64
import io
import math
import struct
import wave
from typing import Tuple

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Cobrinha na Horta • Moderno",
    page_icon="🌿",
    layout="centered",
)

BOARD_W = 500
BOARD_H = 375


def build_tone_wav_base64(start_hz: float, end_hz: float, duration: float, volume: float = 0.35) -> str:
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
            freq = start_hz * ((end_hz / max(1.0, start_hz)) ** p)
            env = math.sin(math.pi * p) ** 0.75
            sample = int(max(-1.0, min(1.0, math.sin(2.0 * math.pi * freq * t) * env * volume)) * 32767)
            frames.extend(struct.pack("<h", sample))
        wav_file.writeframes(bytes(frames))
    return base64.b64encode(buf.getvalue()).decode("ascii")


@st.cache_data
def get_all_sfx() -> Tuple[str, str, str]:
    fruit_wav = build_tone_wav_base64(540.0, 880.0, 0.14, 0.32)
    insect_wav = build_tone_wav_base64(720.0, 1140.0, 0.16, 0.30)
    gameover_wav = build_tone_wav_base64(300.0, 115.0, 0.42, 0.36)
    return fruit_wav, insect_wav, gameover_wav


if "history_df" not in st.session_state:
    st.session_state.history_df = pd.DataFrame(
        columns=["Pontuação", "Frutas", "Insetos", "Velocidade final"]
    )

st.markdown(
    """
    <style>
      .stApp {
        background: radial-gradient(circle at top, #132a1c 0%, #0b1610 65%, #070e0a 100%);
      }
      div[data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 14px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

fruit_b64, insect_b64, gameover_b64 = get_all_sfx()

game_html = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<style>
  * {{
    box-sizing: border-box;
    -webkit-tap-highlight-color: transparent;
  }}
  body {{
    margin: 0;
    padding: 6px;
    font-family: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: transparent;
    color: #f3f7f4;
  }}
  .app-shell {{
    max-width: {BOARD_W}px;
    margin: 0 auto;
    background: linear-gradient(165deg, rgba(255,255,255,0.08), rgba(255,255,255,0.03));
    border: 1px solid rgba(255,255,255,0.14);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-radius: 22px;
    padding: 14px;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
  }}
  .top-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 12px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .brand-badge {{
    width: 38px;
    height: 38px;
    border-radius: 12px;
    background: linear-gradient(135deg, #22c55e, #15803d);
    display: grid;
    place-items: center;
    font-size: 19px;
    box-shadow: 0 6px 18px rgba(34, 197, 94, 0.35);
  }}
  .brand h1 {{
    margin: 0;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #ffffff;
  }}
  .brand span {{
    display: block;
    font-size: 11.5px;
    color: #9ec4ab;
  }}
  .action-group {{
    display: flex;
    gap: 7px;
  }}
  button.icon-btn {{
    border: 1px solid rgba(255,255,255,0.16);
    background: rgba(255,255,255,0.07);
    color: #f3f7f4;
    border-radius: 12px;
    padding: 8px 11px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.12s ease, background 0.15s ease;
    touch-action: manipulation;
  }}
  button.icon-btn:active {{
    transform: scale(0.96);
  }}
  button.icon-btn:hover {{
    background: rgba(255,255,255,0.13);
  }}
  button.btn-primary {{
    border: none;
    background: linear-gradient(135deg, #22c55e, #16a34a);
    color: #06210f;
    border-radius: 12px;
    padding: 9px 16px;
    font-size: 13.5px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 8px 20px rgba(34, 197, 94, 0.32);
    transition: transform 0.12s ease, filter 0.15s ease;
    touch-action: manipulation;
  }}
  button.btn-primary:active {{
    transform: scale(0.97);
  }}
  .hud {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }}
  .stat {{
    background: rgba(10, 22, 15, 0.58);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 14px;
    padding: 8px 10px;
    text-align: center;
  }}
  .stat .label {{
    display: block;
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #8fb89d;
    margin-bottom: 2px;
  }}
  .stat .value {{
    font-size: 16px;
    font-weight: 700;
    color: #ffffff;
    font-variant-numeric: tabular-nums;
  }}
  .canvas-frame {{
    position: relative;
    width: 100%;
    border-radius: 18px;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: inset 0 0 0 1px rgba(255,255,255,0.04), 0 14px 30px rgba(0,0,0,0.4);
    touch-action: none;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: auto;
    touch-action: none;
  }}
  .gameover-modal {{
    display: none;
    position: absolute;
    inset: 0;
    background: rgba(7, 16, 11, 0.80);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 20px;
    gap: 10px;
  }}
  .gameover-modal.active {{
    display: flex;
  }}
  .gameover-pill {{
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(248, 113, 113, 0.18);
    color: #fca5a5;
    border: 1px solid rgba(248, 113, 113, 0.35);
  }}
  .gameover-modal h2 {{
    margin: 0;
    font-size: 24px;
    font-weight: 800;
    color: #ffffff;
  }}
  .gameover-modal p {{
    margin: 0;
    font-size: 14px;
    color: #cfe3d6;
  }}
  .footer-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
    font-size: 11.5px;
    color: #9ec4ab;
  }}
  .legend {{
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  }}
  .legend span {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }}
  .dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
  }}
</style>
</head>
<body>
  <div class="app-shell">
    <div class="top-header">
      <div class="brand">
        <div class="brand-badge">🌱</div>
        <div>
          <h1>Cobrinha na Horta</h1>
          <span>Estufa • Sem obstáculos</span>
        </div>
      </div>
      <div class="action-group">
        <button class="icon-btn" id="btn-sound" type="button">🔊 Som</button>
        <button class="icon-btn" id="btn-reset-top" type="button">↻ Reiniciar</button>
      </div>
    </div>

    <div class="hud">
      <div class="stat"><span class="label">Placar</span><span class="value" id="hud-score">0.0</span></div>
      <div class="stat"><span class="label">Frutas</span><span class="value" id="hud-fruits">0</span></div>
      <div class="stat"><span class="label">Insetos</span><span class="value" id="hud-insects">0</span></div>
      <div class="stat"><span class="label">Ritmo</span><span class="value" id="hud-speed">1.0x</span></div>
    </div>

    <div class="canvas-frame">
      <canvas id="garden" width="{BOARD_W}" height="{BOARD_H}"></canvas>
      <div class="gameover-modal" id="gameover-overlay">
        <span class="gameover-pill">Colisão com o próprio corpo</span>
        <h2>Fim do Jogo</h2>
        <p id="final-score-text">Pontuação final: 0.0</p>
        <button class="btn-primary" id="btn-restart-modal" type="button">Jogar Novamente</button>
      </div>
    </div>

    <div class="footer-bar">
      <div class="legend">
        <span><i class="dot" style="background:#fb7185;"></i>Fruta +1.0 (acelera)</span>
        <span><i class="dot" style="background:#f87171;"></i>Inseto +0.5</span>
      </div>
      <span id="dir-indicator">Toque ou arraste</span>
    </div>
  </div>

<script>
(() => {{
  const COLS = 20;
  const ROWS = 15;
  const CELL = {BOARD_W} / COLS; // 25px

  const INITIAL_INTERVAL = 250;
  const MIN_INTERVAL = 70;
  const SPEED_REDUCTION = 9;

  const FRUITS = [
    {{ name: "Morango", main: "#f43f5e", dark: "#be123c", leaf: "#4ade80", pts: 1.0 }},
    {{ name: "Maçã", main: "#ef4444", dark: "#b91c1c", leaf: "#86efac", pts: 1.0 }},
    {{ name: "Laranja", main: "#fb923c", dark: "#c2410c", leaf: "#4ade80", pts: 1.0 }},
    {{ name: "Amora", main: "#6366f1", dark: "#4338ca", leaf: "#a5b4fc", pts: 1.0 }},
    {{ name: "Pitaya", main: "#ec4899", dark: "#be185d", leaf: "#86efac", pts: 1.0 }},
  ];

  const DIRS = {{
    UP: {{ x: 0, y: -1 }},
    DOWN: {{ x: 0, y: 1 }},
    LEFT: {{ x: -1, y: 0 }},
    RIGHT: {{ x: 1, y: 0 }},
  }};
  const OPP = {{ UP: "DOWN", DOWN: "UP", LEFT: "RIGHT", RIGHT: "LEFT" }};

  const audioClips = {{
    fruit: new Audio("data:audio/wav;base64,{fruit_b64}"),
    insect: new Audio("data:audio/wav;base64,{insect_b64}"),
    gameover: new Audio("data:audio/wav;base64,{gameover_b64}"),
  }};

  const canvas = document.getElementById("garden");
  const ctx = canvas.getContext("2d");

  const hudScore = document.getElementById("hud-score");
  const hudFruits = document.getElementById("hud-fruits");
  const hudInsects = document.getElementById("hud-insects");
  const hudSpeed = document.getElementById("hud-speed");
  const dirIndicator = document.getElementById("dir-indicator");
  const overlay = document.getElementById("gameover-overlay");
  const finalScoreText = document.getElementById("final-score-text");
  const btnSound = document.getElementById("btn-sound");

  let soundOn = true;
  let snake = [];
  let dir = "RIGHT";
  let pendingGrowth = 0;
  let score = 0;
  let fruitsCount = 0;
  let insectsCount = 0;
  let stepInterval = INITIAL_INTERVAL;
  let lastStepTime = 0;
  let fruit = null;
  let insect = null;
  let gameOver = false;
  let pointer = null;

  function playClip(name) {{
    if (!soundOn || !audioClips[name]) return;
    try {{
      audioClips[name].currentTime = 0;
      audioClips[name].play().catch(() => {{}});
    }} catch (_) {{}}
  }}

  function availableCells(extra) {{
    const taken = new Set(snake.map(s => `${{s.x}},${{s.y}}`));
    if (extra) taken.add(`${{extra.x}},${{extra.y}}`);
    const list = [];
    for (let y = 0; y < ROWS; y++) {{
      for (let x = 0; x < COLS; x++) {{
        if (!taken.has(`${{x}},${{y}}`)) list.push({{ x, y }});
      }}
    }}
    return list;
  }}

  function createFruit() {{
    const cells = availableCells(insect);
    const pos = cells.length ? cells[Math.floor(Math.random() * cells.length)] : {{ x: 0, y: 0 }};
    const kind = FRUITS[Math.floor(Math.random() * FRUITS.length)];
    return {{ x: pos.x, y: pos.y, kind }};
  }}

  function createInsect() {{
    const cells = availableCells(fruit);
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
    fruitsCount = 0;
    insectsCount = 0;
    stepInterval = INITIAL_INTERVAL;
    lastStepTime = performance.now();
    fruit = createFruit();
    insect = null;
    gameOver = false;
    pointer = null;
    overlay.classList.remove("active");
    dirIndicator.textContent = "Sentido: Direita";
    refreshHud();
  }}

  function refreshHud() {{
    hudScore.textContent = score.toFixed(1);
    hudFruits.textContent = String(fruitsCount);
    hudInsects.textContent = String(insectsCount);
    hudSpeed.textContent = `${{(INITIAL_INTERVAL / stepInterval).toFixed(1)}}x`;
  }}

  function steerFromPoint(clientX, clientY) {{
    if (gameOver || !snake.length) return;
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;

    const px = ((clientX - rect.left) / rect.width) * canvas.width;
    const py = ((clientY - rect.top) / rect.height) * canvas.height;
    pointer = {{ x: px, y: py }};

    const head = snake[0];
    const hx = (head.x + 0.5) * CELL;
    const hy = (head.y + 0.5) * CELL;
    const dx = px - hx;
    const dy = py - hy;

    if (Math.hypot(dx, dy) < CELL * 0.42) return;

    const desired = Math.abs(dx) > Math.abs(dy)
      ? (dx > 0 ? "RIGHT" : "LEFT")
      : (dy > 0 ? "DOWN" : "UP");

    if (desired !== dir && desired !== OPP[dir]) {{
      dir = desired;
      const labels = {{ UP: "Cima", DOWN: "Baixo", LEFT: "Esquerda", RIGHT: "Direita" }};
      dirIndicator.textContent = `Sentido: ${{labels[dir]}}`;
    }}
  }}

  function advance(now) {{
    if (gameOver) return;

    if (insect && (now - insect.born) > insect.ttl) {{
      insect = null;
    }}
    if (!insect && Math.random() < 0.12) {{
      insect = createInsect();
    }}

    const stepVec = DIRS[dir];
    const head = snake[0];
    const nextHead = {{
      x: (head.x + stepVec.x + COLS) % COLS,
      y: (head.y + stepVec.y + ROWS) % ROWS,
    }};

    const ateFruit = fruit && nextHead.x === fruit.x && nextHead.y === fruit.y;
    const ateInsect = insect && nextHead.x === insect.x && nextHead.y === insect.y;
    const growing = pendingGrowth > 0 || ateFruit || ateInsect;

    const checkBody = growing ? snake : snake.slice(0, -1);
    if (checkBody.some(seg => seg.x === nextHead.x && seg.y === nextHead.y)) {{
      gameOver = true;
      finalScoreText.textContent = `Pontuação final: ${{score.toFixed(1)}}`;
      overlay.classList.add("active");
      playClip("gameover");
      return;
    }}

    const updated = [nextHead, ...snake];
    if (pendingGrowth > 0) {{
      pendingGrowth -= 1;
    }} else if (!ateFruit && !ateInsect) {{
      updated.pop();
    }}
    snake = updated;

    if (ateFruit) {{
      score = Math.round((score + fruit.kind.pts) * 10) / 10;
      fruitsCount += 1;
      pendingGrowth += 1;
      stepInterval = Math.max(MIN_INTERVAL, stepInterval - SPEED_REDUCTION);
      fruit = createFruit();
      playClip("fruit");
      refreshHud();
    }}

    if (ateInsect) {{
      score = Math.round((score + 0.5) * 10) / 10;
      insectsCount += 1;
      pendingGrowth += 1;
      insect = null;
      playClip("insect");
      refreshHud();
    }}
  }}

  function render(now) {{
    // Fundo botânico em canteiros modernos
    for (let y = 0; y < ROWS; y++) {{
      for (let x = 0; x < COLS; x++) {{
        const px = x * CELL;
        const py = y * CELL;
        const isBed = y % 3 !== 0;

        if (!isBed) {{
          ctx.fillStyle = (x + y) % 2 === 0 ? "#2d6a4f" : "#265c44";
        }} else {{
          ctx.fillStyle = (x + y) % 2 === 0 ? "#5c3d28" : "#513522";
        }}
        ctx.fillRect(px, py, CELL, CELL);

        // Linha sutil de grade moderna
        ctx.strokeStyle = "rgba(255, 255, 255, 0.04)";
        ctx.lineWidth = 1;
        ctx.strokeRect(px + 0.5, py + 0.5, CELL - 1, CELL - 1);

        if (!isBed) {{
          ctx.fillStyle = "rgba(167, 243, 208, 0.22)";
          ctx.beginPath();
          ctx.arc(px + CELL * 0.5, py + CELL * 0.5, 1.5, 0, Math.PI * 2);
          ctx.fill();
        }}
      }}
    }}

    // Indicador suave do ponteiro / toque
    if (pointer && !gameOver) {{
      ctx.save();
      ctx.strokeStyle = "rgba(255, 255, 255, 0.38)";
      ctx.fillStyle = "rgba(255, 255, 255, 0.08)";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(pointer.x, pointer.y, 11, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }}

    // Fruta com gradiente e folha
    if (fruit) {{
      const cx = (fruit.x + 0.5) * CELL;
      const cy = (fruit.y + 0.5) * CELL + 1.5;
      const r = CELL * 0.36;

      const grad = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.15, cx, cy, r);
      grad.addColorStop(0, fruit.kind.main);
      grad.addColorStop(1, fruit.kind.dark);

      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fill();

      // Brilho
      ctx.fillStyle = "rgba(255, 255, 255, 0.35)";
      ctx.beginPath();
      ctx.arc(cx - r * 0.32, cy - r * 0.32, r * 0.22, 0, Math.PI * 2);
      ctx.fill();

      // Folha
      ctx.fillStyle = fruit.kind.leaf;
      ctx.beginPath();
      ctx.ellipse(cx + 3.5, cy - r - 1.5, 5.2, 2.7, -0.45, 0, Math.PI * 2);
      ctx.fill();
    }}

    // Inseto (+0.5 pt) com leve pulsação
    if (insect) {{
      const pulse = 1 + Math.sin(now * 0.008) * 0.08;
      const cx = (insect.x + 0.5) * CELL;
      const cy = (insect.y + 0.5) * CELL + 1;
      const r = CELL * 0.32 * pulse;

      ctx.fillStyle = "#f87171";
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = "#111827";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(cx, cy - r + 1);
      ctx.lineTo(cx, cy + r - 1);
      ctx.stroke();

      ctx.fillStyle = "#111827";
      ctx.beginPath();
      ctx.arc(cx - 3.2, cy, 1.5, 0, Math.PI * 2);
      ctx.arc(cx + 3.2, cy + 1.5, 1.5, 0, Math.PI * 2);
      ctx.arc(cx, cy - r * 0.75, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }}

    // Cobrinha em gradiente contínuo
    snake.forEach((seg, idx) => {{
      const cx = (seg.x + 0.5) * CELL;
      const cy = (seg.y + 0.5) * CELL;
      const isHead = idx === 0;
      const ratio = 1 - Math.min(0.45, idx * 0.025);
      const r = CELL * (isHead ? 0.43 : 0.37 * ratio);

      const segGrad = ctx.createRadialGradient(cx - r * 0.25, cy - r * 0.25, r * 0.1, cx, cy, r);
      if (isHead) {{
        segGrad.addColorStop(0, "#4ade80");
        segGrad.addColorStop(1, "#15803d");
      }} else {{
        segGrad.addColorStop(0, "#86efac");
        segGrad.addColorStop(1, "#16a34a");
      }}

      ctx.fillStyle = segGrad;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fill();

      if (isHead) {{
        const d = DIRS[dir];
        const e1x = cx + d.y * 4.2 + d.x * 3.2;
        const e1y = cy - d.x * 4.2 + d.y * 3.2;
        const e2x = cx - d.y * 4.2 + d.x * 3.2;
        const e2y = cy + d.x * 4.2 + d.y * 3.2;

        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(e1x, e1y, 2.8, 0, Math.PI * 2);
        ctx.arc(e2x, e2y, 2.8, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "#052e16";
        ctx.beginPath();
        ctx.arc(e1x + d.x * 0.9, e1y + d.y * 0.9, 1.3, 0, Math.PI * 2);
        ctx.arc(e2x + d.x * 0.9, e2y + d.y * 0.9, 1.3, 0, Math.PI * 2);
        ctx.fill();
      }}
    }});
  }}

  function frame(now) {{
    if (!lastStepTime) lastStepTime = now;
    if (!gameOver && (now - lastStepTime) >= stepInterval) {{
      lastStepTime = now;
      advance(now);
    }}
    render(now);
    requestAnimationFrame(frame);
  }}

  canvas.addEventListener("touchstart", (e) => {{
    if (e.touches && e.touches.length > 0) {{
      e.preventDefault();
      steerFromPoint(e.touches[0].clientX, e.touches[0].clientY);
    }}
  }}, {{ passive: false }});

  canvas.addEventListener("touchmove", (e) => {{
    if (e.touches && e.touches.length > 0) {{
      e.preventDefault();
      steerFromPoint(e.touches[0].clientX, e.touches[0].clientY);
    }}
  }}, {{ passive: false }});

  canvas.addEventListener("pointermove", (e) => {{
    if (e.pointerType === "mouse") {{
      steerFromPoint(e.clientX, e.clientY);
    }}
  }}, {{ passive: true }});

  canvas.addEventListener("pointerdown", (e) => {{
    if (e.pointerType === "mouse") {{
      steerFromPoint(e.clientX, e.clientY);
    }}
  }}, {{ passive: true }});

  btnSound.addEventListener("click", () => {{
    soundOn = !soundOn;
    btnSound.textContent = soundOn ? "🔊 Som" : "🔇 Mudo";
  }});

  document.getElementById("btn-reset-top").addEventListener("click", resetGame);
  document.getElementById("btn-restart-modal").addEventListener("click", resetGame);

  resetGame();
  requestAnimationFrame(frame);
}})();
</script>
</body>
</html>
"""

components.html(game_html, height=585, scrolling=False)

with st.expander("📊 Histórico da sessão (pandas)"):
    st.dataframe(st.session_state.history_df, use_container_width=True, hide_index=True)
