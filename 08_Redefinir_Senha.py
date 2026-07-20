import streamlit as st
from database import get_user_by_reset_token, update_user_password, add_log_entry

st.set_page_config(page_title="Redefinir Senha", layout="centered")
st.subheader("Crie sua Nova Senha")

token = st.query_params.get("token")

if not token:
    st.error("Token de redefinição inválido ou ausente. Por favor, solicite um novo link.")
    st.stop()

user = get_user_by_reset_token(token)

if not user:
    st.error("Token inválido ou expirado. Por favor, solicite um novo link.")
    st.stop()

st.info(f"Redefinindo a senha para o usuário: **{user['username']}**")

with st.form("reset_password_form"):
    new_password = st.text_input("Nova Senha", type="password")
    confirm_password = st.text_input("Confirmar Nova Senha", type="password")
    submitted = st.form_submit_button("Salvar Nova Senha")

    if submitted:
        if not new_password or not confirm_password:
            st.error("Ambos os campos são obrigatórios.")
        elif new_password != confirm_password:
            st.error("As senhas não correspondem.")
        else:
            update_user_password(user["username"], new_password)
            add_log_entry(user["username"], "Reset de Senha", "Usuário resetou a senha via link de e-mail.")
            st.success("Senha redefinida com sucesso! Você já pode fazer login com sua nova senha.")
            st.page_link("app.py", label="Ir para a página de Login")
            st.stop()