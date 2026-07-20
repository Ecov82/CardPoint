import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st

# ======================================
# BANCO DE DADOS (Otimizado para Streamlit)
# ======================================

DB = "cardpoint.db"

@st.cache_resource
def get_connection():
    return sqlite3.connect(DB, check_same_thread=False)

conn = get_connection()
cur = conn.cursor()

# Criação da tabela principal
cur.execute("""
CREATE TABLE IF NOT EXISTS registros(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT,
    ano INTEGER,
    mes INTEGER,
    trimestre TEXT,
    inicio TEXT,
    fim TEXT,
    instituicao TEXT,
    disciplina TEXT,
    atividade TEXT,
    descricao TEXT,
    horas REAL
)
""")
conn.commit()

# Verificação e atualização de colunas (Migração)
colunas_novas = [
    ("ano", "INTEGER"),
    ("mes", "INTEGER"),
    ("trimestre", "TEXT")
]

for coluna, tipo in colunas_novas:
    try:
        cur.execute(f"ALTER TABLE registros ADD COLUMN {coluna} {tipo}")
    except sqlite3.OperationalError:
        pass
conn.commit()

# ======================================
# FUNÇÕES AUXILIARES
# ======================================
def calculate_hours(start_dt, end_dt):
    """Calcula a duração em horas entre dois datetimes."""
    return (end_dt - start_dt).total_seconds() / 3600
# ======================================
# TELA
# ======================================

st.set_page_config(page_title="CardPoint", layout="wide")

st.title("CardPoint")
st.caption("Sistema de Apontamento de Horas")

menu = st.sidebar.radio(
    "Navegação",
    ["Dashboard", "Lançamentos", "Administração"]
)

# ======================================
# TESTAR BANCO
# ======================================

if st.sidebar.button("Testar Banco"):
    try:
        teste = pd.read_sql_query("SELECT COUNT(*) as total FROM registros", conn)
        st.sidebar.success(f"✅ Banco OK! Registros: {teste['total'][0]}")
    except Exception as e:
        st.sidebar.error(f"❌ Erro: {e}")

# ======================================
# REGISTRAR HORA
# ======================================

if menu == "Lançamentos":
    st.subheader("Novo Registro")

    with st.form("form_registro", clear_on_submit=True):
        data = st.date_input("Data")
        col1, col2 = st.columns(2)
        with col1:
            inicio = st.time_input("Hora Inicial")
        with col2:
            fim = st.time_input("Hora Final")
        
        teve_almoco = st.checkbox("Descontar horário de almoço")
        
        almoco_inicio = None
        almoco_fim = None
        if teve_almoco:
            c1, c2 = st.columns(2)
            almoco_inicio = c1.time_input("Início Almoço")
            almoco_fim = c2.time_input("Fim Almoço")

        instituicao = st.selectbox("Instituição", ["SENAI", "Champagnat", "Freelance", "Estudos"])
        disciplina = st.text_input("Disciplina")
        atividade = st.selectbox("Atividade", ["Aula", "Preparação", "Correção", "Reunião", "Azure", "Cyber Security", "Power BI", "Planejamento", "Treinamento", "Outros"])
        descricao = st.text_area("Descrição")
        
        salvar = st.form_submit_button("Salvar Registro")

        if salvar:
            # Cálculo de Horas
            hi = datetime.combine(data, inicio)
            hf = datetime.combine(data, fim)
            
            # Se a hora final for menor que a inicial, assume-se que passou da meia-noite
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

                # VERIFICAÇÃO DE DUPLICIDADE
                registro_existente = pd.read_sql_query(
                    "SELECT * FROM registros WHERE data = ? AND inicio = ? AND fim = ? AND instituicao = ?",
                    conn, params=(str(data), str(inicio), str(fim), instituicao)
                )

                if not registro_existente.empty:
                    st.warning("Já existe um registro idêntico para este horário.")
                else:
                    ano = data.year
                    mes = data.month
                    trimestre = f"T{((data.month - 1) // 3) + 1}"

                    cur.execute(
                        """
                        INSERT INTO registros (data, ano, mes, trimestre, inicio, fim, instituicao, disciplina, atividade, descricao, horas)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (str(data), ano, mes, trimestre, str(inicio), str(fim), instituicao, disciplina, atividade, descricao, round(horas, 2))
                    )
                    conn.commit()
                    st.success(f"✅ Registro salvo: {horas:.2f} horas")

# ======================================
# DASHBOARD
# ======================================

elif menu == "Dashboard":
    df = pd.read_sql_query("SELECT * FROM registros", conn)

    if df.empty:
        st.info("Sem registros cadastrados.")
    else:
        # URL do seu dashboard publicado no Power BI
        power_bi_url = "COLE_A_URL_DO_SEU_POWER_BI_AQUI"

        col_metrica, col_powerbi = st.columns([1, 3])
        with col_metrica:
            st.metric("Horas Totais Acumuladas", f"{df['horas'].sum():.2f} h")
        with col_powerbi:
            st.link_button("Visualizar Dashboard no Power BI ↗️", power_bi_url)

        st.dataframe(df.sort_values(by="data", ascending=False), use_container_width=True)

        st.subheader("Horas por Instituição")
        st.bar_chart(df.groupby("instituicao")["horas"].sum())

        st.divider()
        col_exp1, col_exp2 = st.columns(2)
        
        with col_exp1:
            st.download_button(
                "Exportar CSV",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name="CardPoint_Backup.csv",
                mime="text/csv"
            )
        
        with col_exp2:
            try:
                import io
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, index=False)
                st.download_button(
                    label="Exportar Excel",
                    data=output.getvalue(),
                    file_name="CardPoint_Backup.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            except Exception:
                st.error("Instale 'openpyxl' para exportar em Excel.")

# ======================================
# ADMINISTRAÇÃO (Corrigido)
# ======================================

elif menu == "Administração":
    st.subheader("Gerenciar Registros")

    df = pd.read_sql_query("SELECT * FROM registros ORDER BY id DESC", conn)

    if df.empty:
        st.info("Nenhum registro encontrado.")
    else:
        st.dataframe(df, use_container_width=True)
        st.divider()

        col_adm1, col_adm2 = st.columns(2)

        with col_adm1:
            st.write("### Excluir")
            id_excluir: int | None = st.selectbox("ID para excluir", df["id"], key="del_id")
            confirmar = st.checkbox("Confirmo a exclusão definitiva")
            
            if st.button("Excluir Registro", type="primary"):
                if confirmar and id_excluir is not None:
                    cur.execute("DELETE FROM registros WHERE id=?", (id_excluir,))
                    conn.commit()
                    st.success(f"Registro {id_excluir} removido!")
                    st.rerun()
                else:
                    st.warning("Marque a confirmação para excluir.")

        with col_adm2:
            st.write("### Editar Descrição")
            id_editar: int | None = st.selectbox("ID para editar", df["id"], key="edt_id")
            if id_editar is not None:
                registro = df[df["id"] == id_editar].iloc[0]
                nova_desc = st.text_area("Nova Descrição", value=registro["descricao"], key=f"desc_{id_editar}")
                
                if st.button("Atualizar"):
                    cur.execute("UPDATE registros SET descricao = ? WHERE id = ?", (nova_desc, id_editar))
                    conn.commit()
                    st.success("Descrição atualizada!")
                    st.rerun()
