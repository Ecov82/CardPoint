import streamlit as st
import pandas as pd
import io
from database import get_all_registros
import altair as alt
import locale

st.subheader("Dashboard de Horas")

# Configura o locale para português para obter nomes de meses corretos
try:
    locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')
except locale.Error:
    locale.setlocale(locale.LC_TIME, 'Portuguese_Brazil.1252')

df = get_all_registros()

if not df.empty:
    df['data'] = pd.to_datetime(df['data'])

    # --- FILTROS NA SIDEBAR ---
    st.sidebar.header("Filtros do Dashboard")
    
    instituicoes = df['instituicao'].unique()
    instituicao_selecionada = st.sidebar.multiselect(
        "Filtrar por Instituição:",
        options=instituicoes,
        default=instituicoes
    )

    # Cria uma lista de meses ordenada cronologicamente para o filtro
    df['mes_nome'] = df['data'].dt.strftime('%B').str.capitalize()
    meses_ordenados = df.sort_values('data')['mes_nome'].unique().tolist()

    meses_selecionados = st.sidebar.multiselect(
        "Filtrar por Mês:",
        options=meses_ordenados,
        default=meses_ordenados
    )

    min_data = df['data'].min().date()
    max_data = df['data'].max().date()
    data_selecionada = st.sidebar.date_input(
        "Filtrar por Período:",
        value=(min_data, max_data),
        min_value=min_data,
        max_value=max_data
    )

    # --- APLICANDO FILTROS ---
    # Garante que o range de data é válido
    if len(data_selecionada) == 2:
        df_filtrado = df[
            (df['instituicao'].isin(instituicao_selecionada)) &
            (df['mes_nome'].isin(meses_selecionados)) &
            (df['data'].dt.date >= data_selecionada[0]) &
            (df['data'].dt.date <= data_selecionada[1])
        ]
    else:
        df_filtrado = df.copy() # Mostra tudo se o filtro de data falhar

if df.empty or df_filtrado.empty:
    st.info("Nenhum registro encontrado para os filtros selecionados.")
else:
    # --- MÉTRICAS E VISUALIZAÇÕES ---
    st.metric("Horas Totais (período selecionado)", f"{df_filtrado['horas'].sum():.2f} h")

    st.dataframe(df_filtrado, use_container_width=True, hide_index=True)

    # --- GRÁFICOS ---
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Horas por Instituição")
        
        horas_por_instituicao = df_filtrado.groupby("instituicao")["horas"].sum().reset_index()
        
        chart_instituicao = alt.Chart(horas_por_instituicao).mark_bar().encode(
            x=alt.X('instituicao:N', sort='-y', title='Instituição'),
            y=alt.Y('horas:Q', title='Total de Horas'),
            tooltip=[
                alt.Tooltip('instituicao', title='Instituição'),
                alt.Tooltip('horas', title='Horas', format='.2f')
            ]
        ).interactive()
        st.altair_chart(chart_instituicao, use_container_width=True)

    with col2:
        st.subheader("Horas por Atividade")

        horas_por_atividade = df_filtrado.groupby('atividade')['horas'].sum().reset_index()
        total_geral_horas = df_filtrado['horas'].sum()

        if total_geral_horas > 0:
            horas_por_atividade['percentual'] = (horas_por_atividade['horas'] / total_geral_horas)
        else:
            horas_por_atividade['percentual'] = 0

        chart_atividade = alt.Chart(horas_por_atividade).mark_arc(innerRadius=50).encode(
            theta=alt.Theta(field="horas", type="quantitative"),
            color=alt.Color(field="atividade", type="nominal", title="Atividade"),
            tooltip=[
                alt.Tooltip('atividade', title='Atividade'),
                alt.Tooltip('horas', title='Horas', format='.2f'),
                alt.Tooltip('percentual', title='Percentual', format='.1%')
            ]
        ).properties(
            title='Distribuição de Horas por Atividade'
        )
        st.altair_chart(chart_atividade, use_container_width=True)

    st.subheader("Tendência de Horas ao Longo do Tempo")
    horas_por_dia = df_filtrado.groupby(df_filtrado['data'].dt.date)['horas'].sum().reset_index()

    chart_tendencia = alt.Chart(horas_por_dia).mark_line(
        point=alt.MarkDef(filled=True, size=60) # Adiciona pontos à linha
    ).encode(
        x=alt.X('data:T', title='Data'),
        y=alt.Y('horas:Q', title='Horas Registradas', scale=alt.Scale(zero=False)),
        tooltip=[
            alt.Tooltip('data:T', title='Data', format='%d/%m/%Y'),
            alt.Tooltip('horas:Q', title='Total de Horas', format='.2f')
        ]
    ).properties(
        title='Horas registradas por dia'
    ).interactive()

    st.altair_chart(chart_tendencia, use_container_width=True)

    st.divider()
    st.subheader("Exportar Dados")
    col_exp1, col_exp2 = st.columns(2)
    
    # Botões de download agora exportam os dados filtrados
    st.download_button("Exportar CSV", df_filtrado.to_csv(index=False).encode("utf-8"), "CardPoint_Filtrado.csv", "text/csv", key='csv')
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_filtrado.to_excel(writer, index=False)
    st.download_button("Exportar Excel", output.getvalue(), "CardPoint_Filtrado.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key='excel')