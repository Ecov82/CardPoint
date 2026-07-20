import streamlit as st
import pandas as pd
from database import init_db, get_connection
from auth import is_admin

# ======================================
# CONFIGURAÇÃO INICIAL
# ======================================
st.set_page_config(
    page_title="CardPoint",
    page_icon="assets/favicon.png",  # Caminho para o seu ícone
    layout="wide"
)

# Inicializa o banco de dados na primeira execução
init_db()

st.title("CardPoint")
st.caption("Sistema de Apontamento de Horas")

# ======================================
# SELETOR DE TEMA
# ======================================

# Define as cores do tema escuro
dark_theme_css = """
<style>
    /* Cor de fundo principal */
    .stApp {
        background-color: #0E1117;
    }
    /* Cor do texto principal */
    .stApp, .stApp .stMarkdown, .stApp .stTextInput > div > div > input, .stApp .stTextArea > div > div > textarea {
        color: #FAFAFA;
    }
    /* Cor de fundo da sidebar */
    .st-emotion-cache-16txtl3 {
        background-color: #262730;
    }
    /* Cor de fundo dos expanders */
    .st-emotion-cache-1r4qj8v {
        background-color: #262730;
    }
</style>
"""

if 'dark_theme' not in st.session_state:
    st.session_state.dark_theme = True # Inicia com tema escuro por padrão

is_dark = st.sidebar.toggle("Modo Escuro", value=st.session_state.dark_theme)
st.session_state.dark_theme = is_dark

if st.session_state.dark_theme:
    st.markdown(dark_theme_css, unsafe_allow_html=True)

# ======================================
# NAVEGAÇÃO NA SIDEBAR
# ======================================
st.sidebar.header("Navegação")
st.sidebar.page_link("pages/01_Lançamentos.py", label="Lançamentos", icon="bi-pencil-square")
st.sidebar.page_link("pages/02_Dashboard.py", label="Dashboard", icon="bi-bar-chart-line-fill")

if is_admin():
    st.sidebar.divider()
    st.sidebar.page_link("pages/03_Administração.py", label="Administração", icon="bi-gear-fill")
    st.sidebar.page_link("pages/04_Configurações.py", label="Configurações", icon="bi-tools")
    st.sidebar.page_link("pages/05_Log_de_Atividades.py", label="Log de Atividades", icon="bi-journal-text")


# ======================================
# TESTAR BANCO (Sidebar)
# ======================================
with st.sidebar:
    if st.button("Testar Conexão do Banco"):
        conn = get_connection()
        teste = pd.read_sql_query("SELECT COUNT(*) as total FROM registros", conn)
        st.sidebar.success(f"✅ Banco OK! Registros: {teste['total'][0]}")

# ======================================
# INFORMAÇÕES DO USUÁRIO E LOGOUT
# ======================================
if st.session_state.get("password_correct", False):
    from streamlit_cookies_manager import EncryptedCookieManager
    from database import clear_remember_token

    with st.sidebar:
        st.page_link("pages/06_Meu_Perfil.py", label="Meu Perfil", icon="bi-person-fill")
        st.divider()
        st.info(f"Logado como: **{st.session_state.get('username_logged')}**")
        if st.button("Logout", use_container_width=True):
            # Limpa o token do banco de dados
            clear_remember_token(st.session_state.get("username_logged"))
            # Deleta o cookie
            cookies = EncryptedCookieManager(password=st.secrets["password"])
            cookies.delete("cardpoint_remember_me")
            # Limpa o estado da sessão
            for key in ["password_correct", "username_logged", "user_role"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

# ======================================
# RODAPÉ
# ======================================
with st.sidebar:
    st.divider()
    st.markdown("© 2024 CardPoint")
    st.markdown("Desenvolvido com ❤️")