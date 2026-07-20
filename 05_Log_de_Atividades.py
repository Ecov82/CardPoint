import streamlit as st
import pandas as pd
from auth import check_password, is_admin
from database import get_all_logs, get_all_users, get_logs_by_user
import altair as alt

st.subheader("Log de Atividades do Sistema")

if check_password():
    if not is_admin():
        st.error("🚫 Acesso negado. Você não tem permissão para acessar esta página.")
        st.stop()

    # --- Filtros ---
    col1, col2 = st.columns(2)
    with col1:
        all_users = ["Todos os Usuários"] + get_all_users()
        selected_user = st.selectbox("Filtrar por usuário:", all_users)
    with col2:
        date_range = st.date_input(
            "Filtrar por período:",
            value=(),
            max_value=pd.to_datetime("today").date()
        )
    
    start_date, end_date = (date_range[0], date_range[1]) if len(date_range) == 2 else (None, None)

    # --- Busca dos logs ---
    if selected_user == "Todos os Usuários":
        df_logs = get_all_logs(start_date, end_date)
    else:
        df_logs = get_logs_by_user(selected_user, start_date, end_date)

    if df_logs.empty:
        st.info(f"Nenhuma atividade registrada no log para '{selected_user}'.")
    else:
        with st.expander("Resumo Gráfico das Ações"):
            action_counts = df_logs['acao'].value_counts().reset_index()
            action_counts.columns = ['acao', 'total']

            chart = alt.Chart(action_counts).mark_bar().encode(
                x=alt.X('total:Q', title='Número de Ocorrências'),
                y=alt.Y('acao:N', title='Ação', sort='-x'),
                tooltip=[
                    alt.Tooltip('acao', title='Ação'),
                    alt.Tooltip('total', title='Total')
                ]
            ).properties(
                title=f"Ações mais comuns ({selected_user})"
            ).interactive()

            st.altair_chart(chart, use_container_width=True)


        st.caption(f"Exibindo logs para: **{selected_user}**")
        st.dataframe(
            df_logs,
            use_container_width=True,
            hide_index=True,
            column_config={"timestamp": st.column_config.DatetimeColumn("Data e Hora", format="DD/MM/YYYY - HH:mm:ss")}
        )

        st.download_button(
            label="📥 Exportar Logs para CSV",
            data=df_logs.to_csv(index=False, encoding='utf-8'),
            file_name=f"logs_{selected_user.replace(' ', '_').lower()}.csv",
            mime="text/csv",
            use_container_width=True
        )