import streamlit as st
from database import get_user, get_pwd_context, set_remember_token, get_user_by_token, update_last_login
import secrets
from datetime import datetime, timedelta

COOKIE_NAME = "cardpoint_remember_me"

def is_admin() -> bool:
    """Retorna True se o usuário logado tiver o papel de 'admin'."""
    return st.session_state.get("user_role") == "admin"


def check_password():
    """
    Retorna `True` se o usuário estiver autenticado, caso contrário,
    exibe um formulário de login e retorna `False`.
    """

    # Tenta autenticar via cookie antes de qualquer outra coisa
    if not st.session_state.get("password_correct", False):
        # Importa o gerenciador de cookies aqui para evitar erros de inicialização
        from streamlit_cookies_manager import EncryptedCookieManager
        cookies = EncryptedCookieManager(password=st.secrets["password"]) # Usa a senha do app para criptografar o cookie
        
        token = cookies.get(COOKIE_NAME)
        if token:
            user = get_user_by_token(token)
            if user and user["is_active"]:
                st.session_state["password_correct"] = True
                st.session_state["username_logged"] = user["username"]
                st.session_state["user_role"] = user["role"]
                update_last_login(user["username"])
                st.rerun() # Recarrega a página para refletir o estado de login

    def login_attempt():
        """Verifica se o usuário e a senha inseridos correspondem a um usuário válido."""
        submitted_username = st.session_state.get("username", "")
        submitted_password = st.session_state.get("password", "")
        
        user = get_user(submitted_username)
        pwd_context = get_pwd_context()

        if user and pwd_context.verify(submitted_password, user["hashed_password"]):
            if user["is_active"]:
                st.session_state["password_correct"] = True
                st.session_state["username_logged"] = user["username"]
                st.session_state["user_role"] = user["role"]
                update_last_login(user["username"])
                # Limpa os campos da sessão após o sucesso
                if "password" in st.session_state: del st.session_state["password"]
                if "username" in st.session_state: del st.session_state["username"]

                # Lida com o "Lembre-me"
                if st.session_state.get("remember_me"):
                    from streamlit_cookies_manager import EncryptedCookieManager
                    cookies = EncryptedCookieManager(password=st.secrets["password"])
                    new_token = secrets.token_hex(16)
                    set_remember_token(user["username"], new_token)
                    cookies.set(COOKIE_NAME, new_token, expires_at=datetime.now() + timedelta(days=30))
            else:
                st.session_state["password_correct"] = False
                st.session_state["login_error"] = "🔒 Sua conta está desativada. Entre em contato com um administrador." # Define o erro específico
        else:
            st.session_state["password_correct"] = False

    if st.session_state.get("password_correct", False):
        return True

    # Exibe o formulário de login
    st.text_input("Usuário", on_change=login_attempt, key="username")
    st.text_input("Senha", type="password", on_change=login_attempt, key="password")
    st.checkbox("Lembre-me", key="remember_me")

    st.page_link("pages/07_Esqueci_Senha.py", label="Esqueci minha senha")

    # Exibe a mensagem de erro apropriada
    if "password_correct" in st.session_state and not st.session_state.password_correct:
        login_error_message = st.session_state.get("login_error")
        if login_error_message:
            st.error(login_error_message)
            del st.session_state["login_error"] # Limpa o erro específico após exibir
        else:
            st.error("😕 Usuário ou senha incorretos. Tente novamente.")
    
    return False