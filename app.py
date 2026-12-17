import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Configuração da página
st.set_page_config(
    page_title="Snake 3D Pro",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Estilo customizado para deixar a interface limpa e responsiva
st.markdown(
    """
    <style>
        .block-container { padding-top: 1rem; padding-bottom: 1rem; }
        h1 { text-align: center; margin-bottom: 0.2rem; }
        .sub { text-align: center; color: #94a3b8; margin-bottom: 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🐍 Snake 3D — Mouse & Touch")
st.markdown(
    '<p class="sub">Controle com o ponteiro do mouse ou toque/arraste na tela • Tela aberta (sem paredes) • Colisão apenas com o próprio corpo</p>',
    unsafe_allow_html=True,
)

# Catálogo de frutas estruturado com Pandas
frutas_df = pd.DataFrame(
    [
        {"nome": "Maçã", "emoji": "🍎", "cor": "#ef4444", "brilho": "#fca5a5", "pontos": 1},
        {"nome": "Banana", "emoji": "🍌", "cor": "#eab308", "brilho": "#fef08a", "pontos": 1},
        {"nome": "Uva", "emoji": "🍇", "cor": "#a855f7", "brilho": "#e9d5ff", "pontos": 1},
        {"nome": "Laranja", "emoji": "🍊", "cor": "#f97316", "brilho": "#fdba74", "pontos": 1},
        {"nome": "Melancia", "emoji": "🍉", "cor": "#22c55e", "brilho": "#86efac", "pontos": 1},
        {"nome": "Morango", "emoji": "🍓", "cor": "#f43f5e", "brilho": "#fda4af", "pontos": 1},
        {"nome": "Cereja", "emoji": "🍒", "cor": "#dc2626", "brilho": "#fecaca", "pontos": 1},
        {"nome": "Abacaxi", "emoji": "🍍", "cor": "#facc15", "brilho": "#fef9c3", "pontos": 1},
    ]
)

# Serializa o DataFrame para injetar no motor gráfico do jogo
frutas_json = json.dumps(frutas_df.to_dict(orient="records"), ensure_ascii=False)

# Motor gráfico 3D-like (HTML5 Canvas + JS) com suporte total a Mouse e Touch
game_html = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }}
  body {{
    background: #0f172a;
    color: #f8fafc;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }}
  #hud {{
    width: 100%;
    max-width: 900px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 16px;
    background: linear-gradient(135deg, #1e293b, #0f172a);
    border: 1px solid #334155;
    border-radius: 12px 12px 0 0;
    box-shadow: 0 4px 15px rgba(0,0,0,0.4);
  }}
  .metric {{
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 90px;
  }}
  .metric-label {{
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #94a3b8;
  }}
  .metric-value {{
    font-size: 22px;
    font-weight: 800;
    color: #38bdf8;
    text-shadow: 0 0 10px rgba(56,189,248,0.4);
  }}
  #game-wrap {{
    position: relative;
    width: 100%;
    max-width: 900px;
    aspect-ratio: 16 / 10;
    border: 1px solid #334155;
    border-top: none;
    border-radius: 0 0 12px 12px;
    overflow: hidden;
    background: radial-gradient(circle at center, #1e293b 0%, #090d16 100%);
    box-shadow: 0 20px 50px rgba(0,0,0,0.6);
    touch-action: none;
  }}
  canvas {{
    display: block;
    width: 100%;
    height: 100%;
    cursor: crosshair;
    touch-action: none;
  }}
  #overlay {{
    position: absolute;
    inset: 0;
    background: rgba(9, 13, 22, 0.82);
    backdrop-filter: blur(6px);
    display: none;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 14px;
    z-index: 10;
    text-align: center;
    padding: 20px;
  }}
  #overlay h2 {{
    font-size: clamp(28px, 5vw, 44px);
    color: #f43f5e;
    text-shadow: 0 0 20px rgba(244,63,94,0.5);
    letter-spacing: 2px;
  }}
  #overlay p {{
    font-size: 18px;
    color: #e2e8f0;
  }}
  #btn-restart {{
    margin-top: 8px;
    padding: 14px 36px;
    font-size: 18px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #10b981, #059669);
    border: none;
    border-radius: 999px;
    cursor: pointer;
    box-shadow: 0 8px 25px rgba(16,185,129,0.45);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
  }}
  #btn-restart:hover {{
    transform: translateY(-2px) scale(1.03);
    box-shadow: 0 12px 30px rgba(16,185,129,0.65);
  }}
  #btn-restart:active {{ transform: scale(0.97); }}
</style>
</head>
<body>

<div id="hud">
  <div class="metric">
    <span class="metric-label">Placar</span>
    <span class="metric-value" id="score">0</span>
  </div>
  <div class="metric">
    <span class="metric-label">Velocidade</span>
    <span class="metric-value" id="speed">1.0x</span>
  </div>
  <div class="metric">
    <span class="metric-label">Tamanho</span>
    <span class="metric-value" id="length">10</span>
  </div>
  <div class="metric">
    <span class="metric-label">Recorde</span>
    <span class="metric-value" id="highscore" style="color:#facc15;">0</span>
  </div>
</div>

<div id="game-wrap">
  <canvas id="canvas"></canvas>
  <div id="overlay">
    <h2>FIM DE JOGO</h2>
    <p id="final-stats">Você fez 0 pontos!</p>
    <button id="btn-restart">🔄 Reiniciar Jogo</button>
  </div>
</div>

<script>
const FRUITS = {frutas_json};
const canvas = document.getElementById('canvas');
const ctx = canvas.getContext('2d');
const wrap = document.getElementById('game-wrap');
const overlay = document.getElementById('overlay');
const elScore = document.getElementById('score');
const elSpeed = document.getElementById('speed');
const elLength = document.getElementById('length');
const elHigh = document.getElementById('highscore');
const elFinal = document.getElementById('final-stats');
const btnRestart = document.getElementById('btn-restart');

let W = 900, H = 560;
let highScore = Number(localStorage.getItem('snake3d_high') || 0);
elHigh.textContent = highScore;

// Estado do jogo
let snake = [];
let targetLength = 12;
let segmentSpacing = 8;
let headRadius = 11;
let angle = 0;
let targetAngle = 0;
let baseSpeed = 115; // Velocidade inicial lenta e confortável (px/s)
let currentSpeed = baseSpeed;
let score = 0;
let gameOver = false;
let lastTime = 0;
let pointer = {{ x: 450, y: 280, active: false }};
let fruit = null;
let particles = [];

function resize() {{
  const rect = wrap.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  W = Math.max(320, rect.width);
  H = Math.max(220, rect.height);
  canvas.width = W * dpr;
  canvas.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
window.addEventListener('resize', resize);
resize();

function spawnFruit() {{
  const pad = 40;
  const f = FRUITS[Math.floor(Math.random() * FRUITS.length)];
  fruit = {{
    ...f,
    x: pad + Math.random() * (W - pad * 2),
    y: pad + Math.random() * (H - pad * 2),
    radius: 14,
    pulse: Math.random() * Math.PI * 2
  }};
}}

function spawnParticles(x, y, color) {{
  for (let i = 0; i < 16; i++) {{
    const a = Math.random() * Math.PI * 2;
    const sp = 40 + Math.random() * 140;
    particles.push({{
      x, y,
      vx: Math.cos(a) * sp,
      vy: Math.sin(a) * sp,
      life: 0.45 + Math.random() * 0.25,
      maxLife: 0.7,
      color,
      size: 2 + Math.random() * 4
    }});
  }}
}}

function initGame() {{
  snake = [];
  targetLength = 14;
  score = 0;
  currentSpeed = baseSpeed;
  gameOver = false;
  particles = [];
  angle = 0;
  targetAngle = 0;
  pointer = {{ x: W / 2 + 120, y: H / 2, active: false }};

  const startX = W / 2;
  const startY = H / 2;
  for (let i = 0; i < targetLength; i++) {{
    snake.push({{ x: startX - i * segmentSpacing, y: startY }});
  }}

  spawnFruit();
  updateHUD();
  overlay.style.display = 'none';
  lastTime = performance.now();
}}

function updateHUD() {{
  elScore.textContent = score;
  elSpeed.textContent = (currentSpeed / baseSpeed).toFixed(1) + 'x';
  elLength.textContent = targetLength;
  if (score > highScore) {{
    highScore = score;
    localStorage.setItem('snake3d_high', highScore);
    elHigh.textContent = highScore;
  }}
}}

function updatePointer(clientX, clientY) {{
  const rect = canvas.getBoundingClientRect();
  pointer.x = ((clientX - rect.left) / rect.width) * W;
  pointer.y = ((clientY - rect.top) / rect.height) * H;
  pointer.active = true;
}}

// Controles: Mouse e Touch (Mobile)
canvas.addEventListener('mousemove', (e) => updatePointer(e.clientX, e.clientY));
canvas.addEventListener('touchstart', (e) => {{
  e.preventDefault();
  if (e.touches.length > 0) updatePointer(e.touches[0].clientX, e.touches[0].clientY);
}}, {{ passive: false }});
canvas.addEventListener('touchmove', (e) => {{
  e.preventDefault();
  if (e.touches.length > 0) updatePointer(e.touches[0].clientX, e.touches[0].clientY);
}}, {{ passive: false }});

btnRestart.addEventListener('click', initGame);

function angleDiff(a, b) {{
  let d = b - a;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
}}

function drawGrid3D() {{
  ctx.save();
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.08)';
  ctx.lineWidth = 1;
  const step = 45;
  for (let x = 0; x < W; x += step) {{
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
  }}
  for (let y = 0; y < H; y += step) {{
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
  }}
  ctx.restore();
}}

function step(dt) {{
  if (gameOver) return;

  const head = snake[0];
  if (pointer.active) {{
    targetAngle = Math.atan2(pointer.y - head.y, pointer.x - head.x);
  }}

  // Curva suave em direção ao ponteiro/dedo
  const turnRate = 7.5;
  angle += angleDiff(angle, targetAngle) * Math.min(1, turnRate * dt);

  let nx = head.x + Math.cos(angle) * currentSpeed * dt;
  let ny = head.y + Math.sin(angle) * currentSpeed * dt;

  // Tela aberta (wrap-around sem obstáculos/paredes)
  let wrapped = false;
  if (nx < 0) {{ nx += W; wrapped = true; }}
  else if (nx > W) {{ nx -= W; wrapped = true; }}
  if (ny < 0) {{ ny += H; wrapped = true; }}
  else if (ny > H) {{ ny -= H; wrapped = true; }}

  // Move a cabeça e puxa os segmentos com distância fixa
  snake.unshift({{ x: nx, y: ny, wrapped }});
  for (let i = 1; i < snake.length; i++) {{
    const prev = snake[i - 1];
    const curr = snake[i];
    if (prev.wrapped) continue;
    const dx = curr.x - prev.x;
    const dy = curr.y - prev.y;
    const dist = Math.hypot(dx, dy);
    if (dist > segmentSpacing) {{
      const ratio = segmentSpacing / dist;
      curr.x = prev.x + dx * ratio;
      curr.y = prev.y + dy * ratio;
    }}
  }}
  while (snake.length > targetLength) snake.pop();

  // Verifica colisão com a fruta
  if (fruit) {{
    fruit.pulse += dt * 4.5;
    const distFruit = Math.hypot(nx - fruit.x, ny - fruit.y);
    if (distFruit < headRadius + fruit.radius + 4) {{
      score += fruit.pontos;
      targetLength += 4;
      currentSpeed += 10; // Aumenta a velocidade a cada fruta
      spawnParticles(fruit.x, fruit.y, fruit.cor);
      spawnFruit();
      updateHUD();
    }}
  }}

  // Verifica auto-colisão (ignora os primeiros segmentos perto da cabeça)
  for (let i = 18; i < snake.length; i++) {{
    const seg = snake[i];
    const d = Math.hypot(nx - seg.x, ny - seg.y);
    if (d < headRadius * 1.15) {{
      gameOver = true;
      elFinal.textContent = `Você fez ${{score}} ponto${{score === 1 ? '' : 's'}} • Tamanho ${{targetLength}}`;
      overlay.style.display = 'flex';
      break;
    }}
  }}

  // Atualiza partículas
  for (let i = particles.length - 1; i >= 0; i--) {{
    const p = particles[i];
    p.x += p.vx * dt;
    p.y += p.vy * dt;
    p.life -= dt;
    if (p.life <= 0) particles.splice(i, 1);
  }}
}}

function render() {{
  ctx.clearRect(0, 0, W, H);
  drawGrid3D();

  // Renderiza a fruta com efeito 3D e sombra
  if (fruit) {{
    const scale = 1 + Math.sin(fruit.pulse) * 0.08;
    const r = fruit.radius * scale;

    // Sombra projetada
    ctx.beginPath();
    ctx.ellipse(fruit.x, fruit.y + r * 0.95, r * 0.8, r * 0.35, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0,0,0,0.45)';
    ctx.fill();

    // Brilho radial
    const g = ctx.createRadialGradient(fruit.x - 4, fruit.y - 4, 2, fruit.x, fruit.y, r * 1.4);
    g.addColorStop(0, fruit.brilho);
    g.addColorStop(0.5, fruit.cor);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.beginPath();
    ctx.arc(fruit.x, fruit.y, r * 1.4, 0, Math.PI * 2);
    ctx.fillStyle = g;
    ctx.fill();

    // Emoji da fruta variada
    ctx.font = `${{Math.round(r * 1.7)}}px "Apple Color Emoji", "Segoe UI Emoji", sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(fruit.emoji, fruit.x, fruit.y);
  }}

  // Renderiza a cobra de trás para frente com sombreamento 3D
  for (let i = snake.length - 1; i >= 0; i--) {{
    const seg = snake[i];
    const t = i / snake.length;
    const r = headRadius * (1 - t * 0.42);

    // Sombra 3D
    ctx.beginPath();
    ctx.arc(seg.x + 2, seg.y + 6, r * 0.95, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0,0,0,0.32)';
    ctx.fill();

    // Esfera 3D com gradiente especular
    const grad = ctx.createRadialGradient(
      seg.x - r * 0.35, seg.y - r * 0.35, r * 0.1,
      seg.x, seg.y, r
    );
    if (i === 0) {{
      grad.addColorStop(0, '#bbf7d0');
      grad.addColorStop(0.45, '#10b981');
      grad.addColorStop(1, '#064e3b');
    }} else {{
      const hue = (145 + i * 2) % 190;
      grad.addColorStop(0, `hsl(${{hue}}, 85%, 72%)`);
      grad.addColorStop(0.6, `hsl(${{hue}}, 75%, 42%)`);
      grad.addColorStop(1, `hsl(${{hue}}, 80%, 18%)`);
    }}

    ctx.beginPath();
    ctx.arc(seg.x, seg.y, r, 0, Math.PI * 2);
    ctx.fillStyle = grad;
    ctx.fill();

    // Olhos na cabeça
    if (i === 0) {{
      const ex1 = seg.x + Math.cos(angle - 0.55) * (r * 0.58);
      const ey1 = seg.y + Math.sin(angle - 0.55) * (r * 0.58);
      const ex2 = seg.x + Math.cos(angle + 0.55) * (r * 0.58);
      const ey2 = seg.y + Math.sin(angle + 0.55) * (r * 0.58);

      ctx.fillStyle = '#fff';
      ctx.beginPath(); ctx.arc(ex1, ey1, 3.2, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(ex2, ey2, 3.2, 0, Math.PI * 2); ctx.fill();

      ctx.fillStyle = '#0f172a';
      ctx.beginPath(); ctx.arc(ex1 + Math.cos(angle), ey1 + Math.sin(angle), 1.6, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(ex2 + Math.cos(angle), ey2 + Math.sin(angle), 1.6, 0, Math.PI * 2); ctx.fill();
    }}
  }}

  // Partículas ao comer
  for (const p of particles) {{
    ctx.globalAlpha = Math.max(0, p.life / p.maxLife);
    ctx.fillStyle = p.color;
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
    ctx.fill();
  }}
  ctx.globalAlpha = 1;
}}

function loop(now) {{
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;
  step(dt);
  render();
  requestAnimationFrame(loop);
}}

initGame();
requestAnimationFrame(loop);
</script>
</body>
</html>
"""

# Renderiza o jogo em tela cheia responsiva
components.html(game_html, height=640, scrolling=False)

# Painel expansível mostrando o catálogo de frutas carregado via Pandas
with st.expander("🍎 Ver tabela de frutas do jogo (Pandas DataFrame)"):
    st.dataframe(
        frutas_df[["emoji", "nome", "pontos"]].rename(
            columns={"emoji": "Ícone", "nome": "Fruta", "pontos": "Pontos por Fruta"}
        ),
        use_container_width=True,
        hide_index=True,
    )
