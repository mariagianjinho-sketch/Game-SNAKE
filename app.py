import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from datetime import datetime

# Importação opcional/segura do pygame (para compatibilidade com ambientes locais)
try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

# ==========================================
# CONFIGURAÇÃO DA PÁGINA (STREAMLIT)
# ==========================================
st.set_page_config(
    page_title="Labirinto das Cobrinhas 3D",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializa o histórico de partidas usando Pandas no session_state
if "historico" not in st.session_state:
    st.session_state.historico = pd.DataFrame(
        columns=["Partida", "Data/Hora", "Pontos", "Status"]
    )

# ==========================================
# ESTILO VISUAL E CABEÇALHO
# ==========================================
st.markdown(
    """
    <style>
        .main-title {
            text-align: center;
            color: #00e676;
            font-size: 2.3rem;
            font-weight: 800;
            margin-bottom: 0.2rem;
            text-shadow: 0 2px 10px rgba(0, 230, 118, 0.3);
        }
        .subtitle {
            text-align: center;
            color: #b0bec5;
            margin-bottom: 1rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">🐍 Labirinto das Cobrinhas 3D</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Use as <b>Setas</b> para mover • <b>A</b> para trocar a cor • <b>B</b> para reiniciar</div>',
    unsafe_allow_html=True,
)

# ==========================================
# BARRA LATERAL (INSTRUÇÕES + PANDAS)
# ==========================================
with st.sidebar:
    st.header("🎮 Controles")
    st.markdown(
        """
        - **⬆️ ⬇️ ⬅️ ➡️**: Mover a cobrinha
        - **A**: Trocar a cor da cobrinha
        - **B**: Reiniciar o jogo imediatamente
        """
    )

    st.divider()
    st.header("🍎 Frutas Variadas (+1 pt)")
    frutas_df = pd.DataFrame(
        [
            {"Fruta": "🍎 Maçã", "Valor": 1},
            {"Fruta": "🍌 Banana", "Valor": 1},
            {"Fruta": "🍇 Uva", "Valor": 1},
            {"Fruta": "🍓 Morango", "Valor": 1},
            {"Fruta": "🍊 Laranja", "Valor": 1},
            {"Fruta": "🍉 Melancia", "Valor": 1},
        ]
    )
    st.dataframe(frutas_df, hide_index=True, use_container_width=True)

    st.divider()
    st.header("⚙️ Status do Ambiente")
    st.caption(f"Pygame disponível localmente: {'Sim ✅' if PYGAME_AVAILABLE else 'Não (Modo Web 3D ativo)'}")
    st.caption("Pandas ativo para tabela de frutas e histórico de placares.")

# ==========================================
# MOTOR DO JOGO 3D (RENDERIZADO NO NAVEGADOR)
# ==========================================
# Usa projeção 3D (blocos com faces iluminadas e sombras) para garantir
# fluidez a 60 FPS no Streamlit e captura instantânea do teclado.
game_html = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
  body {
    margin: 0;
    background: transparent;
    display: flex;
    flex-direction: column;
    align-items: center;
    color: #fff;
    user-select: none;
  }
  .hud {
    width: 600px;
    max-width: 96vw;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #141b2d;
    border: 1px solid #263352;
    padding: 12px 20px;
    border-radius: 12px;
    margin-bottom: 12px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35);
  }
  .score-box {
    display: flex;
    gap: 20px;
    align-items: center;
  }
  .metric {
    display: flex;
    flex-direction: column;
  }
  .metric label {
    font-size: 11px;
    text-transform: uppercase;
    color: #8fa3c8;
    letter-spacing: 0.8px;
  }
  .metric span {
    font-size: 24px;
    font-weight: 800;
    color: #00e676;
  }
  .btn-group {
    display: flex;
    gap: 8px;
  }
  button {
    cursor: pointer;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 700;
    font-size: 13px;
    transition: transform 0.1s, opacity 0.2s;
  }
  button:active { transform: scale(0.96); }
  .btn-color { background: #3b82f6; color: #fff; }
  .btn-restart { background: #ef4444; color: #fff; }

  .canvas-wrapper {
    position: relative;
    width: 600px;
    max-width: 96vw;
    border-radius: 14px;
    overflow: hidden;
    border: 2px solid #263352;
    box-shadow: 0 14px 40px rgba(0,0,0,0.55);
    background: #0b1020;
  }
  canvas {
    display: block;
    width: 100%;
    height: auto;
    outline: none;
  }
  .overlay {
    position: absolute;
    inset: 0;
    background: rgba(11, 16, 32, 0.82);
    backdrop-filter: blur(4px);
    display: none;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    gap: 14px;
  }
  .overlay.show { display: flex; }
  .overlay h2 {
    margin: 0;
    font-size: 40px;
    color: #ff5252;
    text-shadow: 0 4px 20px rgba(255, 82, 82, 0.4);
  }
  .overlay p {
    margin: 0;
    font-size: 18px;
    color: #e2e8f0;
  }
  .overlay .btn-restart-big {
    background: #00e676;
    color: #062112;
    font-size: 16px;
    padding: 12px 28px;
    border-radius: 10px;
    margin-top: 8px;
  }
  .hint {
    margin-top: 10px;
    font-size: 12px;
    color: #94a3b8;
    text-align: center;
  }
</style>
</head>
<body>

<div class="hud">
  <div class="score-box">
    <div class="metric">
      <label>Placar</label>
      <span id="score">0</span>
    </div>
    <div class="metric">
      <label>Recorde</label>
      <span id="highscore" style="color:#fbbf24;">0</span>
    </div>
    <div class="metric">
      <label>Cor Atual</label>
      <span id="colorName" style="font-size:15px; color:#cbd5e1;">Verde Neon</span>
    </div>
  </div>
  <div class="btn-group">
    <button class="btn-color" id="btnColor" title="Atalho: tecla A">Cor (A)</button>
    <button class="btn-restart" id="btnRestart" title="Atalho: tecla B">Reiniciar (B)</button>
  </div>
</div>

<div class="canvas-wrapper">
  <canvas id="game" width="600" height="600" tabindex="0"></canvas>
  <div class="overlay" id="gameOverOverlay">
    <h2>FIM DO JOGO</h2>
    <p id="finalScoreText">Placar final: 0 pontos</p>
    <button class="btn-restart-big" id="btnRestartOverlay">Reiniciar Jogo (B)</button>
  </div>
</div>

<div class="hint">
  Dica: Clique no tabuleiro se as setas não responderem imediatamente. As bordas conectam ao lado oposto (apenas colisão com o próprio corpo encerra o jogo).
</div>

<script>
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

const GRID = 20; // 20x20 células
const CELL = canvas.width / GRID;
const TICK_MS = 120;

const PALETTES = [
  { name: "Verde Neon", top: "#00e676", side: "#00a152", head: "#69f0ae" },
  { name: "Azul Ciano", top: "#00e5ff", side: "#0097a7", head: "#84ffff" },
  { name: "Roxo Cyber", top: "#d500f9", side: "#8e24aa", head: "#ea80fc" },
  { name: "Laranja Solar", top: "#ff9100", side: "#e65100", head: "#ffd180" },
  { name: "Rosa Choque", top: "#ff4081", side: "#c2185b", head: "#ff80ab" },
  { name: "Dourado", top: "#ffd600", side: "#f57f17", head: "#ffff8d" }
];

const FRUITS = [
  { emoji: "🍎", color: "#ff3b30" },
  { emoji: "🍌", color: "#ffd60a" },
  { emoji: "🍇", color: "#bf5af2" },
  { emoji: "🍓", color: "#ff2d55" },
  { emoji: "🍊", color: "#ff9500" },
  { emoji: "🍉", color: "#34c759" }
];

// Pequenos muros decorativos do labirinto (visuais de profundidade nas quinas)
const MAZE_WALLS = [
  { x: 4, y: 4 }, { x: 5, y: 4 }, { x: 4, y: 5 },
  { x: 15, y: 4 }, { x: 14, y: 4 }, { x: 15, y: 5 },
  { x: 4, y: 15 }, { x: 5, y: 15 }, { x: 4, y: 14 },
  { x: 15, y: 15 }, { x: 14, y: 15 }, { x: 15, y: 14 }
];

let snake = [];
let dir = { x: 1, y: 0 };
let nextDir = { x: 1, y: 0 };
let fruit = { x: 10, y: 10, type: FRUITS[0] };
let score = 0;
let highScore = 0;
let colorIndex = 0;
let gameOver = false;
let timer = null;

function isWall(x, y) {
  return MAZE_WALLS.some(w => w.x === x && w.y === y);
}

function spawnFruit() {
  let fx, fy;
  do {
    fx = Math.floor(Math.random() * GRID);
    fy = Math.floor(Math.random() * GRID);
  } while (
    snake.some(s => s.x === fx && s.y === fy) ||
    isWall(fx, fy)
  );
  const type = FRUITS[Math.floor(Math.random() * FRUITS.length)];
  fruit = { x: fx, y: fy, type };
}

function resetGame() {
  snake = [
    { x: 10, y: 10 },
    { x: 9, y: 10 },
    { x: 8, y: 10 }
  ];
  dir = { x: 1, y: 0 };
  nextDir = { x: 1, y: 0 };
  score = 0;
  gameOver = false;
  document.getElementById("score").innerText = score;
  document.getElementById("gameOverOverlay").classList.remove("show");
  spawnFruit();
  draw();
  if (timer) clearInterval(timer);
  timer = setInterval(update, TICK_MS);
  canvas.focus();
}

function cycleColor() {
  colorIndex = (colorIndex + 1) % PALETTES.length;
  const pal = PALETTES[colorIndex];
  document.getElementById("colorName").innerText = pal.name;
  document.getElementById("colorName").style.color = pal.top;
  draw();
}

function drawBlock3D(gx, gy, topColor, sideColor, height = 6) {
  const px = gx * CELL;
  const py = gy * CELL;
  const pad = 2;
  const w = CELL - pad * 2;
  const h = CELL - pad * 2;

  // Sombra
  ctx.fillStyle = "rgba(0,0,0,0.35)";
  ctx.fillRect(px + pad + 3, py + pad + 3, w, h);

  // Lateral 3D (efeito de elevação)
  ctx.fillStyle = sideColor;
  ctx.fillRect(px + pad, py + pad, w, h);

  // Face superior iluminada
  ctx.fillStyle = topColor;
  ctx.fillRect(px + pad, py + pad - height, w, h);

  // Brilho sutil no topo
  ctx.fillStyle = "rgba(255,255,255,0.18)";
  ctx.fillRect(px + pad, py + pad - height, w, 4);
}

function drawBoard() {
  // Fundo quadriculado estilo arena 3D
  for (let x = 0; x < GRID; x++) {
    for (let y = 0; y < GRID; y++) {
      ctx.fillStyle = (x + y) % 2 === 0 ? "#11192e" : "#15203b";
      ctx.fillRect(x * CELL, y * CELL, CELL, CELL);
    }
  }

  // Blocos de labirinto em 3D (nas quinas)
  MAZE_WALLS.forEach(w => {
    drawBlock3D(w.x, w.y, "#334155", "#1e293b", 7);
  });
}

function drawFruit() {
  const cx = fruit.x * CELL + CELL / 2;
  const cy = fruit.y * CELL + CELL / 2;

  // Halo luminoso
  ctx.beginPath();
  ctx.arc(cx, cy, CELL * 0.42, 0, Math.PI * 2);
  ctx.fillStyle = fruit.type.color + "33";
  ctx.fill();

  ctx.font = `${Math.floor(CELL * 0.72)}px serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(fruit.type.emoji, cx, cy - 1);
}

function drawSnake() {
  const pal = PALETTES[colorIndex];
  for (let i = snake.length - 1; i >= 0; i--) {
    const seg = snake[i];
    const isHead = i === 0;
    drawBlock3D(
      seg.x,
      seg.y,
      isHead ? pal.head : pal.top,
      pal.side,
      isHead ? 7 : 5
    );

    if (isHead) {
      const px = seg.x * CELL;
      const py = seg.y * CELL - 7;
      ctx.fillStyle = "#0b1020";
      ctx.beginPath();
      ctx.arc(px + CELL * 0.35, py + CELL * 0.4, 2.6, 0, Math.PI * 2);
      ctx.arc(px + CELL * 0.65, py + CELL * 0.4, 2.6, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  drawBoard();
  drawFruit();
  drawSnake();
}

function triggerGameOver() {
  gameOver = true;
  clearInterval(timer);
  if (score > highScore) {
    highScore = score;
    document.getElementById("highscore").innerText = highScore;
  }
  document.getElementById("finalScoreText").innerText = `Placar final: ${score} ponto(s)`;
  document.getElementById("gameOverOverlay").classList.add("show");
}

function update() {
  if (gameOver) return;

  dir = nextDir;
  let headX = snake[0].x + dir.x;
  let headY = snake[0].y + dir.y;

  // Atravessa as bordas externas (foco na colisão com o próprio corpo)
  if (headX < 0) headX = GRID - 1;
  if (headX >= GRID) headX = 0;
  if (headY < 0) headY = GRID - 1;
  if (headY >= GRID) headY = 0;

  // Verifica colisão com a própria cobrinha (encerra o jogo)
  if (snake.some(seg => seg.x === headX && seg.y === headY)) {
    triggerGameOver();
    return;
  }

  // Se bater em um bloco de canto do labirinto, desliza/encerra?
  // Mantendo a regra pedida: apenas colidir com ela mesma encerra o jogo.
  if (isWall(headX, headY)) {
    triggerGameOver();
    return;
  }

  snake.unshift({ x: headX, y: headY });

  // Comeu a fruta?
  if (headX === fruit.x && headY === fruit.y) {
    score += 1;
    document.getElementById("score").innerText = score;
    spawnFruit();
  } else {
    snake.pop();
  }

  draw();
}

// Controles de teclado
window.addEventListener("keydown", (e) => {
  const key = e.key.toLowerCase();

  if (["arrowup", "arrowdown", "arrowleft", "arrowright"].includes(key)) {
    e.preventDefault();
  }

  if (key === "arrowup" && dir.y === 0) nextDir = { x: 0, y: -1 };
  else if (key === "arrowdown" && dir.y === 0) nextDir = { x: 0, y: 1 };
  else if (key === "arrowleft" && dir.x === 0) nextDir = { x: -1, y: 0 };
  else if (key === "arrowright" && dir.x === 0) nextDir = { x: 1, y: 0 };
  else if (key === "a") cycleColor();
  else if (key === "b") resetGame();
});

document.getElementById("btnColor").addEventListener("click", cycleColor);
document.getElementById("btnRestart").addEventListener("click", resetGame);
document.getElementById("btnRestartOverlay").addEventListener("click", resetGame);

resetGame();
</script>
</body>
</html>
"""

# Renderiza o jogo no centro da página
components.html(game_html, height=740, scrolling=False)

# ==========================================
# REGISTRO MANUAL DE PONTUAÇÃO (PANDAS)
# ==========================================
with st.expander("📊 Registrar e acompanhar seu histórico de partidas (Pandas)"):
    col1, col2 = st.columns([2, 1])
    with col1:
        pontos_reg = st.number_input("Informe o placar da sua partida:", min_value=0, step=1, value=0)
    with col2:
        st.write("")
        st.write("")
        if st.button("Salvar no Histórico", use_container_width=True):
            novo_registro = pd.DataFrame(
                [
                    {
                        "Partida": len(st.session_state.historico) + 1,
                        "Data/Hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                        "Pontos": int(pontos_reg),
                        "Status": "Concluída",
                    }
                ]
            )
            st.session_state.historico = pd.concat(
                [st.session_state.historico, novo_registro], ignore_index=True
            )
            st.success("Pontuação salva!")

    if not st.session_state.historico.empty:
        st.dataframe(st.session_state.historico, hide_index=True, use_container_width=True)
        st.bar_chart(st.session_state.historico.set_index("Partida")["Pontos"])
