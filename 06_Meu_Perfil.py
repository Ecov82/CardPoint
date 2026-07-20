import streamlit as st
from database import get_user, update_user_password, get_pwd_context, add_log_entry

st.set_page_config(page_title="Meu Perfil", layout="centered")
st.subheader("Meu Perfil")

if not st.session_state.get("password_correct"):
    st.warning("Por favor, faça login para acessar esta página.")
    st.stop()

username = st.session_state.get("username_logged")
st.write(f"Você está logado como: **{username}**")

with st.form("change_password_form"):
    st.write("#### Alterar Senha")
    current_password = st.text_input("Senha Atual", type="password")
    new_password = st.text_input("Nova Senha", type="password")
    confirm_password = st.text_input("Confirmar Nova Senha", type="password")

    submitted = st.form_submit_button("Alterar Senha")

    if submitted:
        if not all([current_password, new_password, confirm_password]):
            st.error("Todos os campos são obrigatórios.")
        elif new_password != confirm_password:
            st.error("A nova senha e a confirmação não correspondem.")
        else:
            user = get_user(username)
            pwd_context = get_pwd_context()
            if user and pwd_context.verify(current_password, user["hashed_password"]):
                # Senha atual está correta, pode alterar
                update_user_password(username, new_password)
                add_log_entry(username, "Alteração de Senha", "Usuário alterou a própria senha.")
                st.success("Senha alterada com sucesso!")
            else:
                st.error("A senha atual está incorreta.")