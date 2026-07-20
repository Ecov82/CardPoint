import streamlit as st
from config import load_config, save_config
from auth import check_password, is_admin

if check_password():
    if not is_admin():
        st.error("🚫 Acesso negado. Você não tem permissão para acessar esta página.")
        st.stop()

    config = load_config()

    with st.form("settings_form"):
        st.write("#### Configurações do Banco de Dados")
        
        db_file = st.text_input(
            "Nome do Arquivo do Banco de Dados",
            value=config.get("database", {}).get("db_file", "cardpoint.db")
        )

        submitted = st.form_submit_button("Salvar Configurações")

        if submitted:
            # Atualiza o dicionário de configuração
            config["database"]["db_file"] = db_file
            
            # Salva no arquivo .toml
            save_config(config)
            
            st.success("Configurações salvas com sucesso!")
            st.warning("Algumas alterações, como o nome do banco de dados, podem exigir que o aplicativo seja reiniciado para terem efeito.")
            st.info("Para reiniciar, feche o terminal onde o Streamlit está rodando e execute `streamlit run app.py` novamente.")
            st.rerun()