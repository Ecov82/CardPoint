import streamlit as st
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_password_reset_email(to_email: str, reset_link: str):
    """Envia um e-mail de redefinição de senha."""
    email_config = st.secrets.get("email", {})
    sender_email = email_config.get("smtp_user")
    password = email_config.get("smtp_password")

    if not all([sender_email, password]):
        st.error("Configuração de e-mail incompleta nos segredos da aplicação.")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = "CardPoint - Redefinição de Senha"
    message["From"] = sender_email
    message["To"] = to_email

    text = f"Olá,\n\nVocê solicitou a redefinição de sua senha. Clique no link a seguir para criar uma nova senha:\n{reset_link}\n\nSe você não solicitou isso, por favor, ignore este e-mail."
    html = f"""<html><body><p>Olá,</p><p>Você solicitou a redefinição de sua senha. Clique no link a seguir para criar uma nova senha:</p><p><a href="{reset_link}">Redefinir minha senha</a></p><p>O link expirará em 1 hora.</p><p>Se você não solicitou isso, por favor, ignore este e-mail.</p></body></html>"""

    part1 = MIMEText(text, "plain")
    part2 = MIMEText(html, "html")
    message.attach(part1)
    message.attach(part2)

    with smtplib.SMTP(email_config.get("smtp_server"), email_config.get("smtp_port")) as server:
        server.starttls()
        server.login(sender_email, password)
        server.sendmail(sender_email, to_email, message.as_string())