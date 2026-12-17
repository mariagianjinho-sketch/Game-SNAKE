import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Configuração da página
st.set_page_config(
    page_title="Cobrinha na Horta 3D",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Estilo customizado para deixar o layout limpo e focado no jogo
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
            max-width: 1100px;
        }
        h1 {
            color: #2e7d32;
            text-align: center;
            margin-bottom: 0.2rem;
        }
        .subtitulo {
            text-align: center;
            color: #558b2f;
            font-size: 1.05rem;
            margin-bottom: 1rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🐍 Cobrinha na Horta 3D")
st.markdown(
    '<p class="subtitulo">Mova o <b>mouse</b> (ou toque/arraste no <b>celular</b>) para guiar a cobrinha. '
    'Coma as frutas e os insetos, mas cuidado para não bater no próprio corpo!</p>',
    unsafe_allow_html=True,
)

# Jogo completo em HTML5 Canvas com estética 3D, cenário de horta,
# controle suave por mouse/touch, sem obstáculos e reinício instantâneo.
jogo_html = r"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {
    box-sizing: border-box;
    user-select: none;
    -webkit-user-select: none;
    margin: 0;
    padding: 0;
  }
  body {
    background: transparent;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }
  #hud {
    width: 100%;
    max-width: 900px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(135deg, #2e7d32, #1b5e20);
    color: #fff;
    padding: 10px 18px;
    border-radius: 14px 14px 0 0;
    box-shadow: 0 4px 10px rgba(0,0,0,0.2);
    font-size: 16px;
    font-weight: 600;
  }
  .hud-item {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  #canvas-container {
    position: relative;
    width: 100%;
    max-width: 900px;
    border-radius: 0 0 14px 14px;
    overflow: hidden;
    box-shadow: 0 12px 28px rgba(0,0,0,0.35);
    border: 4px solid #3e2723;
    border-top: none;
    touch-action: none;
  }
  canvas {
    display: block;
    width: 100%;
    height: auto;
    cursor: crosshair;
    background: #6d4c41;
  }
  #overlay {
    position: absolute;
    inset: 0;
    background: rgba(20, 35, 18, 0.78);
    backdrop-filter: blur(4px);
    display: none;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: #ffffff;
    text-align: center;
    padding: 20px;
  }
  #overlay h2 {
    font-size: 42px;
    color: #ffeb3b;
    text-shadow: 0 4px 10px rgba(0,0,0,0.6);
    margin-bottom: 10px;
  }
  #overlay p {
    font-size: 22px;
    margin-bottom: 24px;
    color: #e8f5e9;
  }
  #btn-restart {
    background: linear-gradient(180deg, #ffca28, #f57c00);
    color: #3e2723;
    border: none;
    padding: 14px 36px;
    font-size: 20px;
    font-weight: 800;
    border-radius: 50px;
    cursor: pointer;
    box-shadow: 0 6px 0 #b34f00, 0 10px 20px rgba(0,0,0,0.4);
    transition: transform 0.1s ease, box-shadow 0.1s ease;
  }
  #btn-restart:hover {
    filter: brightness(1.06);
  }
  #btn-restart:active {
    transform: translateY(4px);
    box-shadow: 0 2px 0 #b34f00, 0 4px 10px rgba(0,0,0,0.4);
  }
  @media (max-width: 600px) {
    #hud {
      font-size: 13px;
      padding: 8px 12px;
    }
    #overlay h2 { font-size: 32px; }
    #overlay p { font-size: 18px; }
  }
</style>
</head>
<body>

<div id="hud">
  <div class="hud-item">🏆 Placar: <span id="score">0.0</span></div>
  <div class="hud-item">🥇 Recorde: <span id="highscore">0.0</span></div>
  <div class="hud-item">⚡ Velocidade: <span id="speed">1.0x</span></div>
</div>

<div id="canvas-container">
  <canvas id="gameCanvas" width="900" height="540"></canvas>
  <div id="overlay">
    <h2>Fim de Jogo!</h2>
    <p id="final-score">Pontuação final: 0.0</p>
    <button id="btn-restart">🔄 Reiniciar</button>
  </div>
</div>

<script>
(() => {
  const canvas = document.getElementById('gameCanvas');
  const ctx = canvas.getContext('2d');
  const scoreEl = document.getElementById('score');
  const highScoreEl = document.getElementById('highscore');
  const speedEl = document.getElementById('speed');
  const overlay = document.getElementById('overlay');
  const finalScoreEl = document.getElementById('final-score');
  const btnRestart = document.getElementById('btn-restart');

  const W = canvas.width;
  const H = canvas.height;

  // Catálogo de frutas variadas (1 ponto cada)
  const FRUTAS = [
    { nome: 'Maçã', cor: '#e53935', brilho: '#ff8a80', folha: '#43a047', emoji: '🍎' },
    { nome: 'Morango', cor: '#d81b60', brilho: '#ff80ab', folha: '#2e7d32', emoji: '🍓' },
    { nome: 'Laranja', cor: '#fb8c00', brilho: '#ffd180', folha: '#388e3c', emoji: '🍊' },
    { nome: 'Melancia', cor: '#43a047', brilho: '#a5d6a7', folha: '#1b5e20', emoji: '🍉' },
    { nome: 'Uva', cor: '#8e24aa', brilho: '#ea80fc', folha: '#43a047', emoji: '🍇' },
    { nome: 'Cereja', cor: '#c62828', brilho: '#ff5252', folha: '#388e3c', emoji: '🍒' },
    { nome: 'Pera', cor: '#c0ca33', brilho: '#f4ff81', folha: '#33691e', emoji: '🍐' },
    { nome: 'Pêssego', cor: '#ff7043', brilho: '#ffab91', folha: '#2e7d32', emoji: '🍑' },
    { nome: 'Tomate', cor: '#f4511e', brilho: '#ff9e80', folha: '#1b5e20', emoji: '🍅' }
  ];

  // Insetos (0.5 ponto cada)
  const INSETOS = [
    { nome: 'Joaninha', emoji: '🐞' },
    { nome: 'Abelha', emoji: '🐝' },
    { nome: 'Besouro', emoji: '🪲' },
    { nome: 'Grilo', emoji: '🦗' },
    { nome: 'Borboleta', emoji: '🦋' }
  ];

  // Detalhes decorativos da horta (gerados uma vez para manter FPS alto)
  const plantasHorta = [];
  for (let i = 0; i < 42; i++) {
    plantasHorta.push({
      x: 24 + Math.random() * (W - 48),
      y: 24 + Math.random() * (H - 48),
      r: 4 + Math.random() * 6,
      tipo: Math.random() > 0.35 ? 'grama' : 'flor',
      cor: Math.random() > 0.5 ? '#fff59d' : '#f8bbd0'
    });
  }

  let snake = [];
  let headX = W / 2;
  let headY = H / 2;
  let angle = 0;
  let targetX = W / 2 + 120;
  let targetY = H / 2;

  let baseSpeed = 2.0; // Velocidade inicial pequena
  let currentSpeed = baseSpeed;
  let score = 0;
  let highScore = Number(localStorage.getItem('cobrinha_horta_record') || 0);
  let targetLength = 90; // Comprimento inicial em pixels
  let gameOver = false;

  let frutaAtual = null;
  let insetoAtual = null;
  let insetoTimer = 0;
  let animTime = 0;

  highScoreEl.textContent = highScore.toFixed(1);

  function spawnItem(radius = 22) {
    let x, y, valido = false;
    let tentativas = 0;
    while (!valido && tentativas < 60) {
      x = 45 + Math.random() * (W - 90);
      y = 45 + Math.random() * (H - 90);
      valido = true;
      for (let i = 0; i < snake.length; i += 6) {
        const dx = snake[i].x - x;
        const dy = snake[i].y - y;
        if (Math.hypot(dx, dy) < radius + 24) {
          valido = false;
          break;
        }
      }
      tentativas++;
    }
    return { x, y };
  }

  function gerarFruta() {
    const pos = spawnItem(24);
    const f = FRUTAS[Math.floor(Math.random() * FRUTAS.length)];
    frutaAtual = { ...f, x: pos.x, y: pos.y, r: 17 };
  }

  function gerarInseto() {
    const pos = spawnItem(20);
    const ins = INSETOS[Math.floor(Math.random() * INSETOS.length)];
    insetoAtual = {
      ...ins,
      x: pos.x,
      y: pos.y,
      r: 15,
      vx: (Math.random() - 0.5) * 1.1,
      vy: (Math.random() - 0.5) * 1.1
    };
    insetoTimer = 600; // Permanece ~10 segundos na tela
  }

  function resetGame() {
    headX = W / 2;
    headY = H / 2;
    angle = 0;
    targetX = headX + 120;
    targetY = headY;
    baseSpeed = 2.0;
    currentSpeed = baseSpeed;
    score = 0;
    targetLength = 95;
    gameOver = false;
    snake = [];

    for (let i = 0; i < 60; i++) {
      snake.push({ x: headX - i * 1.8, y: headY });
    }

    gerarFruta();
    insetoAtual = null;
    insetoTimer = 180; // Primeiro inseto aparece após alguns segundos

    updateHUD();
    overlay.style.display = 'none';
  }

  function updateHUD() {
    scoreEl.textContent = score.toFixed(1);
    if (score > highScore) {
      highScore = score;
      localStorage.setItem('cobrinha_horta_record', highScore.toFixed(1));
    }
    highScoreEl.textContent = highScore.toFixed(1);
    speedEl.textContent = (currentSpeed / baseSpeed).toFixed(2) + 'x';
  }

  // Controle por mouse e toque (mobile)
  function atualizarAlvo(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const scaleX = W / rect.width;
    const scaleY = H / rect.height;
    targetX = (clientX - rect.left) * scaleX;
    targetY = (clientY - rect.top) * scaleY;
  }

  canvas.addEventListener('mousemove', (e) => {
    if (!gameOver) atualizarAlvo(e.clientX, e.clientY);
  });

  canvas.addEventListener('touchstart', (e) => {
    if (e.touches.length > 0 && !gameOver) {
      atualizarAlvo(e.touches[0].clientX, e.touches[0].clientY);
    }
  }, { passive: true });

  canvas.addEventListener('touchmove', (e) => {
    if (e.touches.length > 0 && !gameOver) {
      atualizarAlvo(e.touches[0].clientX, e.touches[0].clientY);
      e.preventDefault();
    }
  }, { passive: false });

  btnRestart.addEventListener('click', resetGame);

  // Desenha o cenário de fundo com tema de Horta em perspectiva 3D
  function desenharHorta() {
    // Gramado base externo
    const gradFundo = ctx.createLinearGradient(0, 0, 0, H);
    gradFundo.addColorStop(0, '#558b2f');
    gradFundo.addColorStop(1, '#33691e');
    ctx.fillStyle = gradFundo;
    ctx.fillRect(0, 0, W, H);

    // Canteiros de terra em fileiras (efeito 3D com relevo e sombra)
    const faixas = 5;
    const margemY = 30;
    const alturaFaixa = (H - margemY * 2) / faixas;

    for (let i = 0; i < faixas; i++) {
      const y = margemY + i * alturaFaixa + 8;
      const h = alturaFaixa - 18;

      // Sombra do canteiro
      ctx.fillStyle = 'rgba(0, 0, 0, 0.25)';
      ctx.beginPath();
      ctx.roundRect(22, y + 6, W - 44, h, 18);
      ctx.fill();

      // Terra fofa com gradiente 3D
      const gradTerra = ctx.createLinearGradient(0, y, 0, y + h);
      gradTerra.addColorStop(0, '#795548');
      gradTerra.addColorStop(0.5, '#6d4c41');
      gradTerra.addColorStop(1, '#4e342e');
      ctx.fillStyle = gradTerra;
      ctx.beginPath();
      ctx.roundRect(20, y, W - 40, h, 16);
      ctx.fill();

      // Sulcos da terra (linhas de plantio)
      ctx.strokeStyle = 'rgba(62, 39, 35, 0.45)';
      ctx.lineWidth = 3;
      for (let s = 1; s <= 2; s++) {
        ctx.beginPath();
        ctx.moveTo(42, y + (h / 3) * s);
        ctx.lineTo(W - 42, y + (h / 3) * s);
        ctx.stroke();
      }
    }

    // Detalhes sutis de brotinhos e florzinhas da horta
    plantasHorta.forEach(p => {
      if (p.tipo === 'grama') {
        ctx.fillStyle = 'rgba(139, 195, 74, 0.45)';
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = p.cor;
        ctx.globalAlpha = 0.65;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 3.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.globalAlpha = 1;
      }
    });
  }

  function desenharItem3D(item, tamanhoEmoji, flutuacao = 0) {
    // Sombra projetada no chão (efeito 3D)
    ctx.fillStyle = 'rgba(0,0,0,0.32)';
    ctx.beginPath();
    ctx.ellipse(item.x, item.y + 14, item.r * 0.85, item.r * 0.4, 0, 0, Math.PI * 2);
    ctx.fill();

    // Brilho suave ao redor
    const glow = ctx.createRadialGradient(item.x, item.y + flutuacao, 2, item.x, item.y + flutuacao, item.r * 1.45);
    glow.addColorStop(0, 'rgba(255, 255, 255, 0.45)');
    glow.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(item.x, item.y + flutuacao, item.r * 1.45, 0, Math.PI * 2);
    ctx.fill();

    // Emoji da fruta / inseto
    ctx.font = `${tamanhoEmoji}px "Segoe UI Emoji", "Apple Color Emoji", sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(item.emoji, item.x, item.y + flutuacao);
  }

  function desenharCobrinha() {
    // Desenha do rabo até a cabeça com efeito 3D cilíndrico
    for (let i = snake.length - 1; i >= 0; i--) {
      const seg = snake[i];
      const progresso = i / Math.max(1, snake.length - 1);
      const radius = 12 * (1 - progresso * 0.48) + 4;

      // Sombra no solo
      ctx.fillStyle = 'rgba(0, 0, 0, 0.25)';
      ctx.beginPath();
      ctx.arc(seg.x + 3, seg.y + 5, radius, 0, Math.PI * 2);
      ctx.fill();

      // Gradiente 3D do corpo
      const grad = ctx.createRadialGradient(
        seg.x - radius * 0.3,
        seg.y - radius * 0.3,
        radius * 0.15,
        seg.x,
        seg.y,
        radius
      );
      if (i % 6 < 3) {
        grad.addColorStop(0, '#c6ff00');
        grad.addColorStop(0.5, '#64dd17');
        grad.addColorStop(1, '#1b5e20');
      } else {
        grad.addColorStop(0, '#aeea00');
        grad.addColorStop(0.5, '#43a047');
        grad.addColorStop(1, '#0d3b12');
      }

      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(seg.x, seg.y, radius, 0, Math.PI * 2);
      ctx.fill();
    }

    // Cabeça da cobrinha com olhos e língua
    const head = snake[0];
    if (!head) return;

    ctx.save();
    ctx.translate(head.x, head.y);
    ctx.rotate(angle);

    // Língua animada
    const lingua = Math.sin(animTime * 0.25) > 0.2 ? 9 : 4;
    ctx.strokeStyle = '#ff1744';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(14, 0);
    ctx.lineTo(14 + lingua, 0);
    ctx.lineTo(18 + lingua, -3);
    ctx.moveTo(14 + lingua, 0);
    ctx.lineTo(18 + lingua, 3);
    ctx.stroke();

    // Cabeça 3D
    const headGrad = ctx.createRadialGradient(-3, -4, 2, 0, 0, 16);
    headGrad.addColorStop(0, '#eeff41');
    headGrad.addColorStop(0.55, '#558b2f');
    headGrad.addColorStop(1, '#1b5e20');
    ctx.fillStyle = headGrad;
    ctx.beginPath();
    ctx.ellipse(2, 0, 16, 13, 0, 0, Math.PI * 2);
    ctx.fill();

    // Olhos
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(7, -6, 4.2, 0, Math.PI * 2);
    ctx.arc(7, 6, 4.2, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#111';
    ctx.beginPath();
    ctx.arc(8.5, -6, 2.2, 0, Math.PI * 2);
    ctx.arc(8.5, 6, 2.2, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  function finalizarJogo() {
    gameOver = true;
    finalScoreEl.textContent = `Pontuação final: ${score.toFixed(1)} | Recorde: ${highScore.toFixed(1)}`;
    overlay.style.display = 'flex';
  }

  function atualizar() {
    if (gameOver) return;
    animTime++;

    // Suaviza o giro em direção ao ponteiro do mouse ou toque
    const dx = targetX - headX;
    const dy = targetY - headY;
    const desiredAngle = Math.atan2(dy, dx);
    let diff = desiredAngle - angle;
    while (diff > Math.PI) diff -= Math.PI * 2;
    while (diff < -Math.PI) diff += Math.PI * 2;
    angle += diff * 0.14;

    headX += Math.cos(angle) * currentSpeed;
    headY += Math.sin(angle) * currentSpeed;

    // Tela aberta sem obstáculos (atravessa as bordas e sai do outro lado)
    if (headX < 0) headX = W;
    if (headX > W) headX = 0;
    if (headY < 0) headY = H;
    if (headY > H) headY = 0;

    // Evita distorção de segmento ao atravessar a borda
    if (snake.length > 0 && Math.hypot(headX - snake[0].x, headY - snake[0].y) > W / 2) {
      // Marca quebra de linha limpa na teletransportação
      snake.unshift({ x: headX, y: headY });
    } else {
      snake.unshift({ x: headX, y: headY });
    }

    // Mantém o comprimento proporcional ao tamanho acumulado
    const maxSegments = Math.floor(targetLength / Math.max(1.2, currentSpeed * 0.6));
    while (snake.length > maxSegments) {
      snake.pop();
    }

    // Colisão com o próprio corpo
    const skip = Math.max(18, Math.floor(28 / Math.max(1, currentSpeed * 0.4)));
    for (let i = skip; i < snake.length; i++) {
      const s = snake[i];
      const dist = Math.hypot(headX - s.x, headY - s.y);
      if (dist < 11) {
        finalizarJogo();
        return;
      }
    }

    // Colisão com a fruta (+1 ponto, aumenta tamanho e velocidade)
    if (frutaAtual) {
      const d = Math.hypot(headX - frutaAtual.x, headY - frutaAtual.y);
      if (d < frutaAtual.r + 14) {
        score += 1.0;
        targetLength += 26;
        currentSpeed += 0.16;
        updateHUD();
        gerarFruta();
        // chance de aparecer um inseto ao comer fruta
        if (!insetoAtual && Math.random() < 0.75) {
          gerarInseto();
        }
      }
    }

    // Gerenciamento e colisão com o inseto (+0.5 ponto, aumenta tamanho)
    if (insetoAtual) {
      insetoAtual.x += insetoAtual.vx;
      insetoAtual.y += insetoAtual.vy;
      if (insetoAtual.x < 30 || insetoAtual.x > W - 30) insetoAtual.vx *= -1;
      if (insetoAtual.y < 30 || insetoAtual.y > H - 30) insetoAtual.vy *= -1;

      const dIns = Math.hypot(headX - insetoAtual.x, headY - insetoAtual.y);
      if (dIns < insetoAtual.r + 14) {
        score += 0.5;
        targetLength += 14;
        updateHUD();
        insetoAtual = null;
        insetoTimer = 260;
      } else {
        insetoTimer--;
        if (insetoTimer <= 0) {
          insetoAtual = null;
          insetoTimer = 240;
        }
      }
    } else {
      insetoTimer--;
      if (insetoTimer <= 0) {
        gerarInseto();
      }
    }
  }

  function renderizar() {
    desenharHorta();

    const bob = Math.sin(animTime * 0.12) * 3;
    if (frutaAtual) desenharItem3D(frutaAtual, 30, bob);
    if (insetoAtual) desenharItem3D(insetoAtual, 26, Math.cos(animTime * 0.2) * 2.5);

    desenharCobrinha();
  }

  function loop() {
    atualizar();
    renderizar();
    requestAnimationFrame(loop);
  }

  resetGame();
  loop();
})();
</script>
</body>
</html>
"""

# Renderiza o jogo em tela cheia responsiva
components.html(jogo_html, height=630, scrolling=False)

# Tabela de regras e pontuação usando Pandas
with st.expander("📋 Regras do Jogo e Tabela de Pontuação", expanded=False):
    regras_df = pd.DataFrame(
        [
            {"Item": "🍓 Frutas Variadas (Maçã, Morango, Uva, etc.)", "Pontuação": "+1.0 ponto", "Efeito": "Aumenta tamanho e velocidade"},
            {"Item": "🐞 Insetos (Joaninha, Abelha, Grilo, etc.)", "Pontuação": "+0.5 ponto", "Efeito": "Aumenta o tamanho da cobrinha"},
            {"Item": "🐍 Colisão com o próprio corpo", "Pontuação": "Fim de Jogo", "Efeito": "Exibe o botão Reiniciar"},
            {"Item": "🌱 Bordas da Horta", "Pontuação": "Sem obstáculos", "Efeito": "A cobrinha atravessa para o outro lado"},
        ]
    )
    st.dataframe(regras_df, use_container_width=True, hide_index=True)
