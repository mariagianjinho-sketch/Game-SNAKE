import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

# Configuração da página Streamlit
st.set_page_config(
    page_title="Cobrinha na Horta 3D",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Estilo customizado do Streamlit
st.markdown("""
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
        }
        h1 {
            text-align: center;
            color: #2e7d32;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .subtitle {
            text-align: center;
            color: #558b2f;
            margin-bottom: 1rem;
        }
    </style>
""", unsafe_allow_html=True)

st.title("🐍 Cobrinha na Horta 3D")
st.markdown(
    '<p class="subtitle">Controle com o <b>Mouse</b> (PC) ou <b>Toque na Tela</b> (Mobile) • Coma frutas, desvie dos insetos e não bata em si mesmo!</p>',
    unsafe_allow_html=True
)

# Estado da sessão com Pandas para registrar placares/referências (pode ser expandido)
if "tabela_frutas" not in st.session_state:
    st.session_state.tabela_frutas = pd.DataFrame([
        {"Fruta": "🍎 Maçã", "Pontos": 1, "Efeito": "Aumenta tamanho e velocidade"},
        {"Fruta": "🍓 Morango", "Pontos": 1, "Efeito": "Aumenta tamanho e velocidade"},
        {"Fruta": "🍊 Laranja", "Pontos": 1, "Efeito": "Aumenta tamanho e velocidade"},
        {"Fruta": "🍇 Uva", "Pontos": 1, "Efeito": "Aumenta tamanho e velocidade"},
        {"Fruta": "🍉 Melancia", "Pontos": 1, "Efeito": "Aumenta tamanho e velocidade"},
        {"Fruta": "🐞 Joaninha / 🐝 Abelha", "Pontos": "Fim de Jogo", "Efeito": "Obstáculo móvel - Desvie!"},
    ])

# Código do jogo embutido (Canvas 2D com sombreamento/iluminação estilo 3D + Touch/Mouse)
game_html = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<style>
  * {
    box-sizing: border-box;
    user-select: none;
    -webkit-user-select: none;
    touch-action: none;
  }
  body {
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    background: transparent;
    font-family: 'Segoe UI', system-ui, sans-serif;
  }
  #hud {
    width: 100%;
    max-width: 820px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(135deg, #2e7d32, #1b5e20);
    color: #ffffff;
    padding: 10px 20px;
    border-radius: 14px 14px 0 0;
    box-shadow: 0 4px 10px rgba(0,0,0,0.2);
    font-size: 1.1rem;
    font-weight: bold;
  }
  .badge {
    background: rgba(255,255,255,0.2);
    padding: 4px 12px;
    border-radius: 20px;
  }
  #game-container {
    position: relative;
    width: 100%;
    max-width: 820px;
    border-radius: 0 0 14px 14px;
    overflow: hidden;
    box-shadow: 0 12px 28px rgba(0,0,0,0.35);
    border: 4px solid #4e342e;
    border-top: none;
    background-color: #6d4c41;
  }
  canvas {
    display: block;
    width: 100%;
    height: auto;
    cursor: crosshair;
  }
  #overlay {
    position: absolute;
    inset: 0;
    background: rgba(27, 45, 20, 0.78);
    backdrop-filter: blur(4px);
    display: none;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: #fff;
    text-align: center;
    padding: 20px;
  }
  #overlay h2 {
    font-size: 2.6rem;
    margin: 0 0 10px 0;
    color: #ffeb3b;
    text-shadow: 2px 4px 0px #b71c1c;
  }
  #overlay p {
    font-size: 1.3rem;
    margin: 6px 0 22px 0;
  }
  #restartBtn {
    background: linear-gradient(180deg, #ffca28, #f57c00);
    color: #3e2723;
    border: none;
    padding: 14px 36px;
    font-size: 1.25rem;
    font-weight: bold;
    border-radius: 50px;
    cursor: pointer;
    box-shadow: 0 6px 0 #e65100, 0 10px 20px rgba(0,0,0,0.35);
    transition: transform 0.1s, box-shadow 0.1s;
  }
  #restartBtn:active {
    transform: translateY(4px);
    box-shadow: 0 2px 0 #e65100;
  }
</style>
</head>
<body>

<div id="hud">
  <div>🏆 Placar: <span id="scoreVal" class="badge">0</span></div>
  <div>⚡ Velocidade: <span id="speedVal" class="badge">1.0x</span></div>
  <div>🐞 Insetos: <span id="bugVal" class="badge">0</span></div>
</div>

<div id="game-container">
  <canvas id="gameCanvas" width="800" height="520"></canvas>
  <div id="overlay">
    <h2>Fim de Jogo!</h2>
    <p id="finalReason">Você colidiu!</p>
    <p>Placar final: <strong id="finalScore">0</strong> pontos</p>
    <button id="restartBtn">🔄 Reiniciar Jogo</button>
  </div>
</div>

<script>
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
const overlay = document.getElementById('overlay');
const scoreVal = document.getElementById('scoreVal');
const speedVal = document.getElementById('speedVal');
const bugVal = document.getElementById('bugVal');
const finalScore = document.getElementById('finalScore');
const finalReason = document.getElementById('finalReason');
const restartBtn = document.getElementById('restartBtn');

// Configurações da horta (cenário de fundo pré-renderizado para performance)
const W = canvas.width;
const H = canvas.height;
const bgCanvas = document.createElement('canvas');
bgCanvas.width = W;
bgCanvas.height = H;
const bgCtx = bgCanvas.getContext('2d');

function drawGardenBackground() {
  // Base de terra / grama
  bgCtx.fillStyle = '#558b2f';
  bgCtx.fillRect(0, 0, W, H);

  // Canteiros de terra em fileiras (efeito 3D com relevo e sombra)
  const beds = [
    { x: 40, y: 40, w: 330, h: 120 },
    { x: 430, y: 40, w: 330, h: 120 },
    { x: 40, y: 200, w: 330, h: 120 },
    { x: 430, y: 200, w: 330, h: 120 },
    { x: 40, y: 360, w: 330, h: 120 },
    { x: 430, y: 360, w: 330, h: 120 },
  ];

  beds.forEach(b => {
    // Sombra do canteiro
    bgCtx.fillStyle = 'rgba(0, 0, 0, 0.25)';
    bgCtx.beginPath();
    bgCtx.roundRect(b.x + 6, b.y + 8, b.w, b.h, 14);
    bgCtx.fill();

    // Borda de madeira do canteiro
    bgCtx.fillStyle = '#8d6e63';
    bgCtx.beginPath();
    bgCtx.roundRect(b.x, b.y, b.w, b.h, 12);
    bgCtx.fill();

    // Terra fofa escura
    bgCtx.fillStyle = '#5d4037';
    bgCtx.beginPath();
    bgCtx.roundRect(b.x + 8, b.y + 8, b.w - 16, b.h - 16, 8);
    bgCtx.fill();

    // Sulcos na terra
    bgCtx.strokeStyle = '#4e342e';
    bgCtx.lineWidth = 6;
    for (let row = b.y + 28; row < b.y + b.h - 16; row += 26) {
      bgCtx.beginPath();
      bgCtx.moveTo(b.x + 20, row);
      bgCtx.lineTo(b.x + b.w - 20, row);
      bgCtx.stroke();

      // Brotinhos verdes decorativos (sem colisão)
      for (let col = b.x + 42; col < b.x + b.w - 30; col += 55) {
        bgCtx.fillStyle = '#7cb342';
        bgCtx.beginPath();
        bgCtx.ellipse(col - 5, row - 4, 6, 3, -0.5, 0, Math.PI * 2);
        bgCtx.ellipse(col + 5, row - 4, 6, 3, 0.5, 0, Math.PI * 2);
        bgCtx.fill();
      }
    }
  });

  // Folhas e tufos de grama nos corredores
  bgCtx.fillStyle = '#689f38';
  for (let i = 0; i < 60; i++) {
    const gx = Math.random() * W;
    const gy = Math.random() * H;
    bgCtx.beginPath();
    bgCtx.arc(gx, gy, 3 + Math.random() * 4, 0, Math.PI * 2);
    bgCtx.fill();
  }
}

drawGardenBackground();

// Variáveis do jogo
const FRUITS = ['🍎', '🍓', '🍊', '🍇', '🍉', '🍐', '🍒', '🥝'];
const BUGS = ['🐝', '🐞', '🪲', '🦟'];

let snake = [];
let snakeLength = 22;
let speed = 2.0; // Começa devagar
let baseSpeed = 2.0;
let angle = 0;
let targetAngle = 0;
let pointer = { x: W / 2 + 100, y: H / 2 };
let score = 0;
let fruit = null;
let bugs = [];
let gameOver = false;
let animId = null;

function initGame() {
  gameOver = false;
  score = 0;
  speed = baseSpeed;
  snakeLength = 22;
  snake = [];
  const startX = W / 2;
  const startY = H / 2;

  for (let i = 0; i < snakeLength; i++) {
    snake.push({ x: startX - i * 3, y: startY });
  }

  angle = 0;
  targetAngle = 0;
  pointer = { x: startX + 120, y: startY };
  bugs = []; // Tela abre sem obstáculos!

  spawnFruit();
  updateHUD();
  overlay.style.display = 'none';

  if (animId) cancelAnimationFrame(animId);
  loop();
}

function spawnFruit() {
  const margin = 40;
  fruit = {
    x: margin + Math.random() * (W - margin * 2),
    y: margin + Math.random() * (H - margin * 2),
    emoji: FRUITS[Math.floor(Math.random() * FRUITS.length)],
    radius: 18,
    pulse: 0
  };
}

function spawnBug() {
  // Garante que o inseto não nasça em cima da cabeça da cobra
  let bx, by, dist;
  const head = snake[0];
  do {
    bx = 40 + Math.random() * (W - 80);
    by = 40 + Math.random() * (H - 80);
    dist = Math.hypot(bx - head.x, by - head.y);
  } while (dist < 180);

  const bAngle = Math.random() * Math.PI * 2;
  const bSpeed = 1.1 + Math.random() * 1.1;

  bugs.push({
    x: bx,
    y: by,
    vx: Math.cos(bAngle) * bSpeed,
    vy: Math.sin(bAngle) * bSpeed,
    emoji: BUGS[Math.floor(Math.random() * BUGS.length)],
    radius: 15,
    wobble: Math.random() * 10
  });
}

function updateHUD() {
  scoreVal.textContent = score;
  speedVal.textContent = (speed / baseSpeed).toFixed(1) + 'x';
  bugVal.textContent = bugs.length;
}

// Captura de ponteiro (Mouse e Touch Mobile)
function updatePointer(clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  const scaleX = W / rect.width;
  const scaleY = H / rect.height;
  pointer.x = (clientX - rect.left) * scaleX;
  pointer.y = (clientY - rect.top) * scaleY;
}

canvas.addEventListener('mousemove', e => {
  updatePointer(e.clientX, e.clientY);
});

canvas.addEventListener('touchstart', e => {
  if (e.touches.length > 0) {
    updatePointer(e.touches[0].clientX, e.touches[0].clientY);
  }
}, { passive: true });

canvas.addEventListener('touchmove', e => {
  if (e.touches.length > 0) {
    e.preventDefault();
    updatePointer(e.touches[0].clientX, e.touches[0].clientY);
  }
}, { passive: false });

restartBtn.addEventListener('click', initGame);

function endGame(reason) {
  gameOver = true;
  finalReason.textContent = reason;
  finalScore.textContent = score;
  overlay.style.display = 'flex';
}

function update() {
  if (gameOver) return;

  const head = snake[0];
  const dx = pointer.x - head.x;
  const dy = pointer.y - head.y;

  // Só altera direção se o ponteiro estiver um pouco afastado
  if (Math.hypot(dx, dy) > 8) {
    targetAngle = Math.atan2(dy, dx);
  }

  // Suavização da curva (efeito natural de cobrinha)
  let diff = targetAngle - angle;
  while (diff < -Math.PI) diff += Math.PI * 2;
  while (diff > Math.PI) diff -= Math.PI * 2;
  angle += diff * 0.14;

  // Nova posição da cabeça
  let newX = head.x + Math.cos(angle) * speed;
  let newY = head.y + Math.sin(angle) * speed;

  // Atravessa bordas suavemente (wrap-around) para focar em não colidir consigo mesmo
  if (newX < 0) newX = W;
  if (newX > W) newX = 0;
  if (newY < 0) newY = H;
  if (newY > H) newY = 0;

  snake.unshift({ x: newX, y: newY });

  while (snake.length > snakeLength) {
    snake.pop();
  }

  // Colisão com a fruta
  if (fruit) {
    fruit.pulse += 0.1;
    const distFruit = Math.hypot(newX - fruit.x, newY - fruit.y);
    if (distFruit < fruit.radius + 14) {
      score += 1;
      snakeLength += 10; // Cresce a cobrinha
      speed = Math.min(baseSpeed + score * 0.18, 6.5); // Aumenta velocidade gradualmente
      spawnBug(); // Aparece um inseto para desviar
      spawnFruit();
      updateHUD();
    }
  }

  // Movimento e colisão com insetos
  for (let i = 0; i < bugs.length; i++) {
    const b = bugs[i];
    b.wobble += 0.15;
    b.x += b.vx + Math.sin(b.wobble) * 0.6;
    b.y += b.vy + Math.cos(b.wobble) * 0.6;

    // Rebater nas bordas da horta
    if (b.x < 20 || b.x > W - 20) b.vx *= -1;
    if (b.y < 20 || b.y > H - 20) b.vy *= -1;

    // Colisão com a cabeça da cobrinha
    if (Math.hypot(newX - b.x, newY - b.y) < b.radius + 10) {
      endGame(`Você esbarrou em um inseto (${b.emoji})!`);
      return;
    }
  }

  // Autocolisão (pula os primeiros segmentos próximos da cabeça e evita falsos positivos no wrap)
  for (let i = 18; i < snake.length; i++) {
    const seg = snake[i];
    const distSelf = Math.hypot(newX - seg.x, newY - seg.y);
    if (distSelf < 11) {
      endGame('A cobrinha colidiu com ela mesma!');
      return;
    }
  }
}

function draw() {
  // Fundo da horta
  ctx.drawImage(bgCanvas, 0, 0);

  // Sombra projetada da fruta (efeito 3D)
  if (fruit) {
    const scale = 1 + Math.sin(fruit.pulse) * 0.08;
    ctx.fillStyle = 'rgba(0, 0, 0, 0.35)';
    ctx.beginPath();
    ctx.ellipse(fruit.x, fruit.y + 14, 14 * scale, 6 * scale, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.save();
    ctx.translate(fruit.x, fruit.y);
    ctx.scale(scale, scale);
    ctx.font = '32px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(fruit.emoji, 0, 0);
    ctx.restore();
  }

  // Insetos (obstáculos móveis)
  bugs.forEach(b => {
    ctx.fillStyle = 'rgba(0, 0, 0, 0.3)';
    ctx.beginPath();
    ctx.ellipse(b.x, b.y + 12, 12, 5, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.font = '26px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(b.emoji, b.x, b.y);
  });

  // Corpo da cobrinha em estilo 3D (sombras + gradiente esférico)
  for (let i = snake.length - 1; i >= 0; i--) {
    const seg = snake[i];
    const isHead = (i === 0);
    const radius = isHead ? 13 : Math.max(7, 12 - (i / snake.length) * 4);

    // Sombra do segmento
    ctx.fillStyle = 'rgba(0, 0, 0, 0.25)';
    ctx.beginPath();
    ctx.arc(seg.x + 3, seg.y + 5, radius, 0, Math.PI * 2);
    ctx.fill();

    // Gradiente radial para efeito esférico 3D
    const grad = ctx.createRadialGradient(
      seg.x - radius * 0.35,
      seg.y - radius * 0.35,
      radius * 0.1,
      seg.x,
      seg.y,
      radius
    );

    if (isHead) {
      grad.addColorStop(0, '#c6ff00');
      grad.addColorStop(0.6, '#64dd17');
      grad.addColorStop(1, '#1b5e20');
    } else if (i % 6 < 3) {
      grad.addColorStop(0, '#b2ff59');
      grad.addColorStop(0.7, '#43a047');
      grad.addColorStop(1, '#1b5e20');
    } else {
      grad.addColorStop(0, '#ffee58');
      grad.addColorStop(0.7, '#388e3c');
      grad.addColorStop(1, '#1b5e20');
    }

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(seg.x, seg.y, radius, 0, Math.PI * 2);
    ctx.fill();

    // Olhos na cabeça
    if (isHead) {
      const eyeOffsetX = Math.cos(angle + 0.6) * 6;
      const eyeOffsetY = Math.sin(angle + 0.6) * 6;
      const eyeOffsetX2 = Math.cos(angle - 0.6) * 6;
      const eyeOffsetY2 = Math.sin(angle - 0.6) * 6;

      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(seg.x + eyeOffsetX, seg.y + eyeOffsetY, 3.5, 0, Math.PI * 2);
      ctx.arc(seg.x + eyeOffsetX2, seg.y + eyeOffsetY2, 3.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#000000';
      ctx.beginPath();
      ctx.arc(seg.x + eyeOffsetX + Math.cos(angle)*1.2, seg.y + eyeOffsetY + Math.sin(angle)*1.2, 1.8, 0, Math.PI * 2);
      ctx.arc(seg.x + eyeOffsetX2 + Math.cos(angle)*1.2, seg.y + eyeOffsetY2 + Math.sin(angle)*1.2, 1.8, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}

function loop() {
  update();
  draw();
  if (!gameOver) {
    animId = requestAnimationFrame(loop);
  }
}

// Inicia automaticamente
initGame();
</script>
</body>
</html>
"""

components.html(game_html, height=620, scrolling=False)

with st.expander("📋 Guia da Horta (Tabela gerada com Pandas)"):
    st.dataframe(st.session_state.tabela_frutas, use_container_width=True, hide_index=True)
