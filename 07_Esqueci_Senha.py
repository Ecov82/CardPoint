import streamlit as st
from database import get_user_by_email, set_password_reset_token
from email_service import send_password_reset_email

st.set_page_config(page_title="Esqueci Minha Senha", layout="centered")
st.subheader("Recuperação de Senha")

email = st.text_input("Digite seu e-mail cadastrado")

if st.button("Enviar Link de Redefinição"):
    if not email:
        st.warning("Por favor, digite seu e-mail.")
    else:
        user = get_user_by_email(email)
        if user:
            # Gera o token e o link
            token = set_password_reset_token(user["username"])
            base_url = st.secrets.get("app", {}).get("base_url", "http://localhost:8501")
            reset_link = f"{base_url}/Redefinir_Senha?token={token}"
            
            # Envia o e-mail
            send_password_reset_email(user["email"], reset_link)
            
            st.success("Se o e-mail estiver cadastrado, um link de redefinição foi enviado. Verifique sua caixa de entrada.")
        else:
            # Mostra a mesma mensagem para não revelar quais e-mails estão cadastrados
            st.success("Se o e-mail estiver cadastrado, um link de redefinição foi enviado. Verifique sua caixa de entrada.")