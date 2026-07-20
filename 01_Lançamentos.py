import streamlit as st
import pandas as pd
from datetime import datetime
from database import add_registro, check_duplicate_registro, get_instituicoes, get_atividades, get_disciplinas
from services import calculate_hours

st.subheader("Novo Registro")

with st.form("form_registro", clear_on_submit=True):
    data = st.date_input("Data")
    col1, col2 = st.columns(2)
    inicio = col1.time_input("Hora Inicial")
    fim = col2.time_input("Hora Final")
    
    teve_almoco = st.checkbox("Descontar horário de almoço")
    
    almoco_inicio = None
    almoco_fim = None
    if teve_almoco:
        c1, c2 = st.columns(2)
        almoco_inicio = c1.time_input("Início Almoço")
        almoco_fim = c2.time_input("Fim Almoço")

    instituicao = st.selectbox("Instituição", get_instituicoes())
    atividade = st.selectbox("Atividade", get_atividades())
    disciplina = st.selectbox("Disciplina", get_disciplinas())
    descricao = st.text_area("Descrição")
    
    salvar = st.form_submit_button("Salvar Registro")

    if salvar:
        hi = datetime.combine(data, inicio)
        hf = datetime.combine(data, fim)
        
        if hf <= hi:
            st.error("Erro: A hora final deve ser maior que a hora inicial.")
        else:
            horas = calculate_hours(hi, hf)

            if teve_almoco and almoco_inicio and almoco_fim:
                alm_i = datetime.combine(data, almoco_inicio)
                alm_f = datetime.combine(data, almoco_fim)
                if alm_f > alm_i:
                    horas -= calculate_hours(alm_i, alm_f)
                else:
                    st.warning("O horário final do almoço deve ser maior que o inicial. O desconto não foi aplicado.")

            if check_duplicate_registro(data, inicio, fim, instituicao):
                st.warning("Já existe um registro idêntico para este horário.")
            else:
                add_registro(data, inicio, fim, instituicao, disciplina, atividade, descricao, horas)
                st.success(f"✅ Registro salvo: {horas:.2f} horas")