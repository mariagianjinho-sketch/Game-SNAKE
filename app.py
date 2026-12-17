import base64
import io
import math
import random
import struct
import time
import wave
from typing import Dict, List, Optional, Tuple

# Configura o Pygame para renderizar em memória sem exigir display gráfico nativo
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pandas as pd
import pygame
import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Configurações gerais do jogo (tema Horta)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Cobrinha na Horta",
    page_icon="🍓",
    layout="centered",
)

GRID_COLS = 24
GRID_ROWS = 18
CELL_SIZE = 28
BOARD_W = GRID_COLS * CELL_SIZE
BOARD_H = GRID_ROWS * CELL_SIZE

INITIAL_STEP_INTERVAL = 0.24  # Velocidade pequena no início (segundos por passo)
MIN_STEP_INTERVAL = 0.065     # Limite máximo de velocidade
SPEED_STEP_REDUCTION = 0.008  # Aceleração a cada fruta comida

FRUITS = [
    {"name": "Morango", "color": (225, 45, 75), "accent": (110, 200, 70), "points": 1.0},
    {"name": "Maçã", "color": (215, 55, 45), "accent": (95, 165, 55), "points": 1.0},
    {"name": "Laranja", "color": (245, 145, 25), "accent": (80, 175, 65), "points": 1.0},
    {"name": "Mirtilo", "color": (65, 95, 215), "accent": (135, 165, 255), "points": 1.0},
    {"name": "Pêssego", "color": (248, 165, 115), "accent": (215, 95, 85), "points": 1.0},
]

INSECT = {
    "name": "Joaninha",
    "body": (220, 35, 35),
    "head": (30, 30, 35),
    "spot": (25, 25, 30),
    "wing": (255, 120, 120),
    "points": 0.5,
}

DIRECTIONS: Dict[str, Tuple[int, int]] = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}

OPPOSITE: Dict[str, str] = {
    "UP": "DOWN",
    "DOWN": "UP",
    "LEFT": "RIGHT",
    "RIGHT": "LEFT",
}


# ---------------------------------------------------------------------------
# Síntese de efeitos sonoros (WAV em memória, sem arquivos externos)
# ---------------------------------------------------------------------------
@st.cache_data
def generate_sfx_base64(effect: str) -> str:
    sample_rate = 22050
    buf = io.BytesIO()

    if effect == "fruit":
        duration = 0.14
        freqs = (520.0, 780.0)
    elif effect == "insect":
        duration = 0.18
        freqs = (660.0, 990.0)
    elif effect == "turn":
        duration = 0.04
        freqs = (310.0, 340.0)
    else:  # gameover
        duration = 0.42
        freqs = (320.0, 140.0)

    total_samples = int(sample_rate * duration)
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for i in range(total_samples):
            t = i / sample_rate
            progress = i / max(1, total_samples - 1)
            freq = freqs[0] + (freqs[1] - freqs[0]) * progress
            envelope = (1.0 - progress) ** 1.4
            wave_val = math.sin(2.0 * math.pi * freq * t)
            if effect == "gameover":
                wave_val = 0.7 * wave_val + 0.3 * math.sin(2.0 * math.pi * (freq * 0.5) * t)
            sample = int(max(-1.0, min(1.0, wave_val * envelope * 0.45)) * 32767)
            frames.extend(struct.pack("<h", sample))

        wav_file.writeframes(bytes(frames))

    return base64.b64encode(buf.getvalue()).decode("ascii")


def play_sfx(effect: str, enabled: bool) -> None:
    if not enabled:
        return
    b64 = generate_sfx_base64(effect)
    st.session_state.last_sfx = {"id": time.time_ns(), "b64": b64}


# ---------------------------------------------------------------------------
# Estado inicial do jogo
# ---------------------------------------------------------------------------
def init_game_state(reset_history: bool = False) -> None:
    center_x, center_y = GRID_COLS // 2, GRID_ROWS // 2
    snake = [(center_x, center_y), (center_x - 1, center_y), (center_x - 2, center_y)]

    st.session_state.snake = snake
    st.session_state.direction = "RIGHT"
    st.session_state.pending_growth = 0
    st.session_state.score = 0.0
    st.session_state.fruits_eaten = 0
    st.session_state.insects_eaten = 0
    st.session_state.step_interval = INITIAL_STEP_INTERVAL
    st.session_state.last_step_time = time.time()
    st.session_state.game_over = False
    st.session_state.game_over_reason = ""
    st.session_state.recorded_round = False

    st.session_state.fruit = spawn_fruit(snake, None)
    st.session_state.insect = None
    st.session_state.insect_spawn_time = 0.0

    if "sound_enabled" not in st.session_state:
        st.session_state.sound_enabled = True
    if "last_sfx" not in st.session_state:
        st.session_state.last_sfx = None
    if reset_history or "history_df" not in st.session_state:
        st.session_state.history_df = pd.DataFrame(
            columns=["Pontuação", "Frutas", "Insetos", "Velocidade (passos/s)"]
        )


def free_cells(snake: List[Tuple[int, int]], extra_occupied: Optional[Tuple[int, int]] = None) -> List[Tuple[int, int]]:
    occupied = set(snake)
    if extra_occupied is not None:
        occupied.add(extra_occupied)
    return [(x, y) for x in range(GRID_COLS) for y in range(GRID_ROWS) if (x, y) not in occupied]


def spawn_fruit(snake: List[Tuple[int, int]], insect_pos: Optional[Tuple[int, int]]) -> Dict:
    cells = free_cells(snake, insect_pos)
    pos = random.choice(cells) if cells else (0, 0)
    kind = random.choice(FRUITS)
    return {"pos": pos, "kind": kind}


def spawn_insect(snake: List[Tuple[int, int]], fruit_pos: Tuple[int, int]) -> Optional[Dict]:
    cells = [c for c in free_cells(snake, fruit_pos) if c != fruit_pos]
    if not cells:
        return None
    return {"pos": random.choice(cells), "born_at": time.time(), "ttl": 12.0}


# ---------------------------------------------------------------------------
# Direção via ponteiro do mouse / touch na tela
# ---------------------------------------------------------------------------
def steer_toward_pointer(pointer_x: float, pointer_y: float) -> None:
    if st.session_state.game_over:
        return
    head_gx, head_gy = st.session_state.snake[0]
    head_px = (head_gx + 0.5) * CELL_SIZE
    head_py = (head_gy + 0.5) * CELL_SIZE

    dx = pointer_x - head_px
    dy = pointer_y - head_py

    # Ignora deslocamentos mínimos em cima da própria cabeça
    if math.hypot(dx, dy) < CELL_SIZE * 0.45:
        return

    if abs(dx) > abs(dy):
        desired = "RIGHT" if dx > 0 else "LEFT"
    else:
        desired = "DOWN" if dy > 0 else "UP"

    current = st.session_state.direction
    if desired != current and desired != OPPOSITE[current]:
        st.session_state.direction = desired
        play_sfx("turn", st.session_state.sound_enabled)


# ---------------------------------------------------------------------------
# Atualização lógica de um passo da cobrinha
# ---------------------------------------------------------------------------
def step_game() -> None:
    if st.session_state.game_over:
        return

    now = time.time()

    # Expira inseto após alguns segundos para manter dinamismo
    insect = st.session_state.insect
    if insect is not None and (now - insect["born_at"]) > insect["ttl"]:
        st.session_state.insect = None
        insect = None

    # Chance periódica de surgir um inseto na horta
    if insect is None and random.random() < 0.14:
        st.session_state.insect = spawn_insect(st.session_state.snake, st.session_state.fruit["pos"])
        insect = st.session_state.insect

    dx, dy = DIRECTIONS[st.session_state.direction]
    head_x, head_y = st.session_state.snake[0]

    # Sem obstáculos e bordas abertas (passa para o lado oposto sem bloquear)
    new_head = ((head_x + dx) % GRID_COLS, (head_y + dy) % GRID_ROWS)

    will_grow = st.session_state.pending_growth > 0
    ate_fruit = new_head == st.session_state.fruit["pos"]
    ate_insect = insect is not None and new_head == insect["pos"]

    if ate_fruit or ate_insect:
        will_grow = True

    # Colisão com o próprio corpo encerra o jogo
    body_to_check = st.session_state.snake if will_grow else st.session_state.snake[:-1]
    if new_head in body_to_check:
        st.session_state.game_over = True
        st.session_state.game_over_reason = "A cobrinha colidiu com o próprio corpo!"
        play_sfx("gameover", st.session_state.sound_enabled)
        record_round_if_needed()
        return

    new_snake = [new_head] + st.session_state.snake
    if st.session_state.pending_growth > 0:
        st.session_state.pending_growth -= 1
    elif not (ate_fruit or ate_insect):
        new_snake.pop()

    st.session_state.snake = new_snake

    if ate_fruit:
        pts = st.session_state.fruit["kind"]["points"]
        st.session_state.score = round(st.session_state.score + pts, 1)
        st.session_state.fruits_eaten += 1
        st.session_state.pending_growth += 1
        st.session_state.step_interval = max(
            MIN_STEP_INTERVAL, st.session_state.step_interval - SPEED_STEP_REDUCTION
        )
        play_sfx("fruit", st.session_state.sound_enabled)
        current_insect_pos = st.session_state.insect["pos"] if st.session_state.insect else None
        st.session_state.fruit = spawn_fruit(new_snake, current_insect_pos)

    if ate_insect:
        st.session_state.score = round(st.session_state.score + INSECT["points"], 1)
        st.session_state.insects_eaten += 1
        st.session_state.pending_growth += 1
        st.session_state.insect = None
        play_sfx("insect", st.session_state.sound_enabled)


def record_round_if_needed() -> None:
    if st.session_state.recorded_round:
        return
    speed_cps = round(1.0 / max(0.01, st.session_state.step_interval), 2)
    new_row = pd.DataFrame(
        [
            {
                "Pontuação": st.session_state.score,
                "Frutas": st.session_state.fruits_eaten,
                "Insetos": st.session_state.insects_eaten,
                "Velocidade (passos/s)": speed_cps,
            }
        ]
    )
    st.session_state.history_df = pd.concat([new_row, st.session_state.history_df], ignore_index=True)
    st.session_state.recorded_round = True


# ---------------------------------------------------------------------------
# Renderização com Pygame no cenário de Horta
# ---------------------------------------------------------------------------
@st.cache_resource
def init_pygame_surface() -> pygame.Surface:
    pygame.init()
    return pygame.Surface((BOARD_W, BOARD_H))


def render_garden_frame() -> str:
    surf = init_pygame_surface()

    # Fundo de horta: canteiros alternados de terra fofa e faixa de grama
    for gy in range(GRID_ROWS):
        for gx in range(GRID_COLS):
            rect = pygame.Rect(gx * CELL_SIZE, gy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            if gy % 3 == 0:
                base_col = (72, 148, 62) if (gx + gy) % 2 == 0 else (64, 136, 55)
            else:
                base_col = (118, 82, 52) if (gx + gy) % 2 == 0 else (108, 74, 46)
            pygame.draw.rect(surf, base_col, rect)

            # Detalhes sutis de sulco/grama
            if gy % 3 == 0:
                pygame.draw.line(surf, (88, 168, 74), (rect.left + 5, rect.bottom - 5), (rect.left + 8, rect.bottom - 12), 2)
            else:
                pygame.draw.circle(surf, (92, 62, 38), (rect.left + 8, rect.top + 8), 2)
                pygame.draw.circle(surf, (134, 96, 62), (rect.right - 9, rect.bottom - 8), 2)

    # Borda decorativa de cerca/canteiro
    pygame.draw.rect(surf, (82, 128, 52), pygame.Rect(0, 0, BOARD_W, BOARD_H), 4)

    # Desenha fruta
    fruit = st.session_state.fruit
    fx, fy = fruit["pos"]
    f_center = ((fx + 0.5) * CELL_SIZE, (fy + 0.5) * CELL_SIZE)
    f_color = fruit["kind"]["color"]
    a_color = fruit["kind"]["accent"]
    pygame.draw.circle(surf, f_color, (int(f_center[0]), int(f_center[1]) + 2), CELL_SIZE // 2 - 4)
    # Folhinha da fruta
    pygame.draw.ellipse(surf, a_color, (int(f_center[0]), int(f_center[1]) - CELL_SIZE // 2 + 1, 10, 6))

    # Desenha inseto (+0.5 pt)
    insect = st.session_state.insect
    if insect is not None:
        ix, iy = insect["pos"]
        icx = int((ix + 0.5) * CELL_SIZE)
        icy = int((iy + 0.5) * CELL_SIZE)
        r = CELL_SIZE // 2 - 4
        pygame.draw.circle(surf, INSECT["body"], (icx, icy + 1), r)
        pygame.draw.line(surf, INSECT["spot"], (icx, icy - r + 2), (icx, icy + r), 2)
        pygame.draw.circle(surf, INSECT["spot"], (icx - 4, icy), 2)
        pygame.draw.circle(surf, INSECT["spot"], (icx + 4, icy + 2), 2)
        pygame.draw.circle(surf, INSECT["head"], (icx, icy - r + 1), 4)

    # Desenha cobrinha
    snake = st.session_state.snake
    for idx, (sx, sy) in enumerate(snake):
        cx = int((sx + 0.5) * CELL_SIZE)
        cy = int((sy + 0.5) * CELL_SIZE)
        radius = CELL_SIZE // 2 - (2 if idx == 0 else 3)
        seg_color = (42, 168, 92) if idx == 0 else (68, 196, 114)
        pygame.draw.circle(surf, seg_color, (cx, cy), radius)
        pygame.draw.circle(surf, (25, 115, 62), (cx, cy), radius, 2)

        if idx == 0:
            dx, dy = DIRECTIONS[st.session_state.direction]
            eye_offset_x = dy * 4 + dx * 4
            eye_offset_y = -dx * 4 + dy * 4
            pygame.draw.circle(surf, (255, 255, 255), (cx + eye_offset_x, cy + eye_offset_y), 3)
            pygame.draw.circle(surf, (20, 20, 20), (cx + eye_offset_x, cy + eye_offset_y), 1)

    png_bytes = io.BytesIO()
    pygame.image.save(surf, png_bytes, "PNG")
    return base64.b64encode(png_bytes.getvalue()).decode("ascii")


# ---------------------------------------------------------------------------
# Interface Streamlit + Controle por Ponteiro / Mouse / Touch
# ---------------------------------------------------------------------------
if "snake" not in st.session_state:
    init_game_state()

# Loop de passo enquanto o jogo está ativo
if not st.session_state.game_over:
    now = time.time()
    if (now - st.session_state.last_step_time) >= st.session_state.step_interval:
        st.session_state.last_step_time = now
        step_game()

st.title("🍓 Cobrinha na Horta")
st.caption("Mova o mouse ou toque na tela sobre a horta para guiar a cobrinha. Frutas = +1 pt (e aceleram) | Insetos = +0,5 pt.")

# Placar e controles superiores
c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
with c1:
    st.metric("Placar", f"{st.session_state.score:.1f} pts")
with c2:
    st.metric("Frutas", st.session_state.fruits_eaten)
with c3:
    st.metric("Insetos", st.session_state.insects_eaten)
with c4:
    vel_atual = round(1.0 / max(0.01, st.session_state.step_interval), 1)
    st.metric("Velocidade", f"{vel_atual}x")

top_bar_left, top_bar_right = st.columns([2, 1])
with top_bar_left:
    st.session_state.sound_enabled = st.toggle("🔊 Efeitos de som", value=st.session_state.sound_enabled)
with top_bar_right:
    if st.button("🔄 Reiniciar", use_container_width=True):
        init_game_state()
        st.rerun()

# Reproduz efeito sonoro mais recente via HTML5 audio
if st.session_state.last_sfx is not None:
    sfx_id = st.session_state.last_sfx["id"]
    sfx_b64 = st.session_state.last_sfx["b64"]
    components.html(
        f"""
        <audio id="sfx_{sfx_id}" autoplay>
            <source src="data:audio/wav;base64,{sfx_b64}" type="audio/wav" />
        </audio>
        <script>
            const a = document.getElementById("sfx_{sfx_id}");
            if (a) {{ a.play().catch(() => {{}}); }}
        </script>
        """,
        height=0,
    )
    st.session_state.last_sfx = None

frame_b64 = render_garden_frame()

# Área interativa com ponteiro do mouse e touch
pointer_html = f"""
<div id="garden-wrap" style="display:flex; flex-direction:column; align-items:center; touch-action:none; user-select:none;">
    <canvas id="garden-canvas" width="{BOARD_W}" height="{BOARD_H}"
        style="width:100%; max-width:{BOARD_W}px; height:auto; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.22); cursor:crosshair; touch-action:none;">
    </canvas>
    <div id="dir-badge" style="margin-top:8px; font-family:sans-serif; font-size:13px; color:#3b522c;">
        Sentido atual: <b>{st.session_state.direction}</b> — arraste ou mova o ponteiro sobre a horta
    </div>
</div>
<script>
(function() {{
    const canvas = document.getElementById("garden-canvas");
    const ctx = canvas.getContext("2d");
    const img = new Image();
    img.src = "data:image/png;base64,{frame_b64}";
    img.onload = () => {{
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    }};

    function sendPointer(clientX, clientY) {{
        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        const px = (clientX - rect.left) * scaleX;
        const py = (clientY - rect.top) * scaleY;

        // Atualiza URL query param sem recarregar a página bruscamente
        const url = new URL(window.parent.location);
        url.searchParams.set("px", Math.round(px));
        url.searchParams.set("py", Math.round(py));
        url.searchParams.set("pt", Date.now());
        window.parent.history.replaceState({{}}, "", url);
    }}

    canvas.addEventListener("pointermove", (e) => {{
        sendPointer(e.clientX, e.clientY);
    }}, {{ passive: true }});

    canvas.addEventListener("pointerdown", (e) => {{
        sendPointer(e.clientX, e.clientY);
    }}, {{ passive: true }});

    canvas.addEventListener("touchmove", (e) => {{
        if (e.touches && e.touches.length > 0) {{
            sendPointer(e.touches[0].clientX, e.touches[0].clientY);
        }}
    }}, {{ passive: true }});
}})();
</script>
"""

components.html(pointer_html, height=BOARD_H + 46)

# Lê coordenadas do ponteiro enviadas via query params quando disponíveis
q_params = st.query_params
if "px" in q_params and "py" in q_params and "pt" in q_params:
    try:
        px_val = float(q_params["px"])
        py_val = float(q_params["py"])
        pt_val = str(q_params["pt"])
        if st.session_state.get("last_pointer_ts") != pt_val:
            st.session_state.last_pointer_ts = pt_val
            steer_toward_pointer(px_val, py_val)
    except ValueError:
        pass

# Tela de Fim de Jogo com botão de reiniciar
if st.session_state.game_over:
    st.error(f"**Fim do Jogo!** {st.session_state.game_over_reason} — Pontuação final: **{st.session_state.score:.1f}**.")
    if st.button("▶️ Reiniciar Partida", type="primary", use_container_width=True):
        init_game_state()
        st.rerun()

# Tabela de histórico usando pandas
if not st.session_state.history_df.empty:
    st.subheader("📊 Histórico da Sessão")
    st.dataframe(st.session_state.history_df, use_container_width=True, hide_index=True)

# Avança o loop enquanto o jogo estiver rodando
if not st.session_state.game_over:
    time.sleep(min(0.08, st.session_state.step_interval / 2.5))
    st.rerun()
