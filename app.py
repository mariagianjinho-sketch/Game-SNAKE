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
