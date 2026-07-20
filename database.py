import sqlite3
import streamlit as st
import pandas as pd
from datetime import date, timedelta, datetime
from config import get_db_file
import secrets

from passlib.context import CryptContext
DB_FILE = get_db_file()
@st.cache_resource
def get_connection():
    """Estabelece e armazena em cache a conexão com o banco de dados SQLite."""
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Permite acessar colunas por nome
    return conn

@st.cache_resource
def get_pwd_context() -> CryptContext:
    return CryptContext(schemes=["bcrypt"], deprecated="auto")

def _populate_dim_date(conn: sqlite3.Connection, start_date: date, end_date: date):
    """Popula a tabela dim_data com um range de datas."""
    cur = conn.cursor()
    current_date = start_date
    while current_date <= end_date:
        cur.execute(
            """
            INSERT OR IGNORE INTO dim_data (data_id, data_completa, ano, mes, nome_mes, trimestre, dia_semana)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(current_date.strftime("%Y%m%d")),
                current_date,
                current_date.year,
                current_date.month,
                current_date.strftime("%B"),
                f"T{(current_date.month - 1) // 3 + 1}",
                current_date.strftime("%A")
            )
        )
        current_date += timedelta(days=1)
    conn.commit()
    
def init_db():
    """
    Inicializa o banco de dados. Cria a tabela 'registros' se não existir
    e executa migrações para adicionar novas colunas.
    """
    conn = get_connection()
    cur = conn.cursor()

    # Criação da tabela principal
    cur.execute("""
    CREATE TABLE IF NOT EXISTS registros(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT, ano INTEGER, mes INTEGER, trimestre TEXT,
        inicio TEXT, fim TEXT,
        instituicao TEXT, disciplina TEXT, atividade TEXT,
        descricao TEXT, horas REAL
    )""")

    # Tabela de Dimensão de Tempo (para Power BI)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS dim_data (
        data_id INTEGER PRIMARY KEY, -- Formato YYYYMMDD
        data_completa DATE NOT NULL,
        ano INTEGER NOT NULL,
        mes INTEGER NOT NULL,
        nome_mes TEXT NOT NULL,
        trimestre TEXT NOT NULL,
        dia_semana TEXT NOT NULL
    )""")

    # Tabelas de Dimensão para Filtros Dinâmicos
    cur.execute("""
    CREATE TABLE IF NOT EXISTS dim_instituicao (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT UNIQUE NOT NULL
    )""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS dim_atividade (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT UNIQUE NOT NULL
    )""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS dim_disciplina (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT UNIQUE NOT NULL
    )""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS log_atividades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        usuario TEXT NOT NULL,
        acao TEXT NOT NULL,
        detalhes TEXT
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        hashed_password TEXT NOT NULL,
        role TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1,
        email TEXT UNIQUE,
        password_reset_token TEXT,
        password_reset_expires DATETIME,
        remember_token_hash TEXT,
        remember_token_expires DATETIME
    )""")

    # Migração para adicionar colunas de reset de senha e email
    try:
        cur.execute("ALTER TABLE users ADD COLUMN email TEXT UNIQUE")
        cur.execute("ALTER TABLE users ADD COLUMN password_reset_token TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN password_reset_expires DATETIME")
    except sqlite3.OperationalError:
        pass # A coluna já existe

    # Migração para adicionar colunas de "lembrar-me"
    try:
        cur.execute("ALTER TABLE users ADD COLUMN remember_token_hash TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN remember_token_expires DATETIME")
    except sqlite3.OperationalError:
        pass # A coluna já existe

    # Migração para adicionar a coluna last_login
    try:
        cur.execute("ALTER TABLE users ADD COLUMN last_login DATETIME")
    except sqlite3.OperationalError:
        pass # A coluna já existe

    # Pre-popula as tabelas de dimensão com valores iniciais
    initial_instituicoes = ["SENAI", "Champagnat", "Freelance", "Estudos"]
    initial_atividades = ["Aula", "Preparação", "Correção", "Reunião", "Azure", "Cyber Security", "Power BI", "Planejamento", "Treinamento", "Outros"]
    initial_disciplinas = ["N/A"] # Adiciona um valor padrão
    
    cur.executemany("INSERT OR IGNORE INTO dim_instituicao (nome) VALUES (?)", [(i,) for i in initial_instituicoes])
    cur.executemany("INSERT OR IGNORE INTO dim_atividade (nome) VALUES (?)", [(a,) for a in initial_atividades])
    cur.executemany("INSERT OR IGNORE INTO dim_disciplina (nome) VALUES (?)", [(d,) for d in initial_disciplinas])

    # Migra usuários do secrets.toml para o banco de dados (se necessário)
    pwd_context = get_pwd_context()
    for user in st.secrets.get("users", []):
        user_exists = cur.execute("SELECT 1 FROM users WHERE username = ?", (user["username"],)).fetchone()
        if not user_exists:
            hashed_password = pwd_context.hash(user["password"])
            cur.execute(
                "INSERT INTO users (username, hashed_password, role, email) VALUES (?, ?, ?, ?)",
                (user["username"], hashed_password, user["role"], user.get("email"))
            )

    # Popula a dim_data com datas do ano corrente e do próximo ano
    today = date.today()
    _populate_dim_date(conn, date(today.year, 1, 1), date(today.year + 1, 12, 31))
    
    conn.commit()

# ======================================
# FUNÇÕES CRUD (Create, Read, Update, Delete)
# ======================================

def add_registro(data, inicio, fim, instituicao, disciplina, atividade, descricao, horas):
    """Adiciona um novo registro de horas."""
    conn = get_connection()
    ano = data.year
    mes = data.month
    trimestre = f"T{((data.month - 1) // 3) + 1}"
    
    conn.execute(
        """
        INSERT INTO registros (data, ano, mes, trimestre, inicio, fim, instituicao, disciplina, atividade, descricao, horas)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        (str(data), ano, mes, trimestre, str(inicio), str(fim), instituicao, disciplina, atividade, descricao, round(horas, 2))
    )
    conn.commit()

def get_all_registros() -> pd.DataFrame:
    """Retorna todos os registros como um DataFrame pandas."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM registros ORDER BY data DESC, id DESC", conn)
    return df

def check_duplicate_registro(data, inicio, fim, instituicao) -> bool:
    """Verifica se um registro idêntico já existe. Retorna True se for duplicado."""
    conn = get_connection()
    query = "SELECT 1 FROM registros WHERE data = ? AND inicio = ? AND fim = ? AND instituicao = ? LIMIT 1"
    result = conn.execute(query, (str(data), str(inicio), str(fim), instituicao)).fetchone()
    return result is not None

def delete_registro(id: int):
    """Exclui um registro pelo seu ID."""
    conn = get_connection()
    conn.execute("DELETE FROM registros WHERE id=?", (id,))
    conn.commit()

def update_registro_descricao(id: int, nova_desc: str):
    """Atualiza a descrição de um registro."""
    conn = get_connection()
    conn.execute("UPDATE registros SET descricao = ? WHERE id = ?", (nova_desc, id))
    conn.commit()

# ======================================
# FUNÇÕES DE DIMENSÕES (Filtros)
# ======================================

def get_instituicoes() -> list[str]:
    """Retorna uma lista de todas as instituições cadastradas."""
    conn = get_connection()
    rows = conn.execute("SELECT nome FROM dim_instituicao ORDER BY nome").fetchall()
    return [row['nome'] for row in rows]

def get_atividades() -> list[str]:
    """Retorna uma lista de todas as atividades cadastradas."""
    conn = get_connection()
    rows = conn.execute("SELECT nome FROM dim_atividade ORDER BY nome").fetchall()
    return [row['nome'] for row in rows]

def get_disciplinas() -> list[str]:
    """Retorna uma lista de todas as disciplinas cadastradas."""
    conn = get_connection()
    rows = conn.execute("SELECT nome FROM dim_disciplina ORDER BY nome").fetchall()
    return [row['nome'] for row in rows]

def add_item_dimensao(tabela: str, nome: str):
    """Adiciona um novo item a uma tabela de dimensão (instituicao ou atividade)."""
    if not nome.strip():
        return # Não adiciona strings vazias
    conn = get_connection()
    conn.execute(f"INSERT OR IGNORE INTO {tabela} (nome) VALUES (?)", (nome,))
    conn.commit()

def delete_item_dimensao(tabela: str, nome: str) -> str | None:
    """
    Exclui um item de uma tabela de dimensão se não estiver em uso.
    Retorna uma mensagem de erro se o item estiver em uso, caso contrário None.
    """
    conn = get_connection()
    coluna_registros = tabela.replace('dim_', '')
    
    is_in_use = conn.execute(f"SELECT 1 FROM registros WHERE {coluna_registros} = ? LIMIT 1", (nome,)).fetchone()
    if is_in_use:
        return f"Não é possível excluir '{nome}', pois está em uso em um ou mais registros."
    
    conn.execute(f"DELETE FROM {tabela} WHERE nome = ?", (nome,))
    conn.commit()
    return None

# ======================================
# FUNÇÕES DE LOG
# ======================================

def add_log_entry(usuario: str, acao: str, detalhes: str = ""):
    """Adiciona uma entrada no log de atividades."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO log_atividades (usuario, acao, detalhes) VALUES (?, ?, ?)",
        (usuario, acao, detalhes)
    )
    conn.commit()

def get_all_logs(start_date=None, end_date=None) -> pd.DataFrame:
    """Retorna todos os logs de atividades, opcionalmente filtrados por data."""
    conn = get_connection()
    query = "SELECT timestamp, usuario, acao, detalhes FROM log_atividades"
    conditions = []
    params = []

    if start_date:
        conditions.append("DATE(timestamp) >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("DATE(timestamp) <= ?")
        params.append(end_date)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    
    query += " ORDER BY timestamp DESC"
    df = pd.read_sql_query(query, conn, params=params)
    return df

def get_logs_by_user(usuario: str, start_date=None, end_date=None) -> pd.DataFrame:
    """Retorna todos os logs de um usuário específico, opcionalmente filtrados por data."""
    conn = get_connection()
    query = "SELECT timestamp, usuario, acao, detalhes FROM log_atividades WHERE usuario = ?"
    params = [usuario]

    if start_date:
        query += " AND DATE(timestamp) >= ?"
        params.append(start_date)
    if end_date:
        query += " AND DATE(timestamp) <= ?"
        params.append(end_date)

    query += " ORDER BY timestamp DESC"
    df = pd.read_sql_query(query, conn, params=params)
    return df

# ======================================
# FUNÇÕES DE USUÁRIO
# ======================================

def get_all_users() -> list[str]:
    """Retorna uma lista de todos os usernames cadastrados."""
    conn = get_connection()
    rows = conn.execute("SELECT username FROM users ORDER BY username").fetchall()
    return [row['username'] for row in rows]

def add_user(username: str, password: str, role: str, email: str | None = None):
    """Adiciona um novo usuário ao banco de dados."""
    conn = get_connection()
    pwd_context = get_pwd_context()
    hashed_password = pwd_context.hash(password)
    conn.execute(
        "INSERT OR IGNORE INTO users (username, hashed_password, role, email) VALUES (?, ?, ?, ?)",
        (username, hashed_password, role, email))
    conn.commit()

def get_user(username: str):
    """Busca um usuário pelo nome de usuário."""
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    return user

def get_registro_by_id(id: int):
    """Busca um único registro pelo seu ID."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM registros WHERE id = ?", (id,)).fetchone()
    return dict(row) if row else None

def get_registros_count() -> int:
    """Retorna o número total de registros."""
    conn = get_connection()
    return conn.execute("SELECT COUNT(*) FROM registros").fetchone()[0]

def get_registros_summary_by_month() -> pd.DataFrame:
    """Retorna um resumo do total de registros por ano/mês."""
    conn = get_connection()
    query = """
        SELECT
            ano,
            mes,
            COUNT(*) as total_registros
        FROM registros
        GROUP BY ano, mes
        ORDER BY ano, mes
    """
    df = pd.read_sql_query(query, conn)
    return df

def search_registros_count(search_term: str) -> int:
    """Retorna o número de registros que correspondem ao termo de busca."""
    conn = get_connection()
    search_pattern = f"%{search_term}%"
    query = """
        SELECT COUNT(*) FROM registros
        WHERE instituicao LIKE ? OR disciplina LIKE ? OR atividade LIKE ? OR descricao LIKE ?
    """
    return conn.execute(query, (search_pattern, search_pattern, search_pattern, search_pattern)).fetchone()[0]

# Whitelist de colunas permitidas para ordenação para evitar injeção de SQL
VALID_SORT_COLUMNS = ["id", "data", "instituicao", "disciplina", "atividade", "horas"]

def get_registros_paginated(limit: int, offset: int, sort_by: str, sort_order: str) -> pd.DataFrame:
    """Busca registros de forma paginada com ordenação customizada."""
    conn = get_connection()
    
    # Validação para segurança
    if sort_by not in VALID_SORT_COLUMNS:
        sort_by = "id"
    if sort_order.upper() not in ["ASC", "DESC"]:
        sort_order = "DESC"

    query = f"SELECT * FROM registros ORDER BY {sort_by} {sort_order} LIMIT ? OFFSET ?"
    df = pd.read_sql_query(query, conn, params=(limit, offset))
    return df

def search_registros_paginated(search_term: str, limit: int, offset: int, sort_by: str, sort_order: str) -> pd.DataFrame:
    """Busca registros de forma paginada."""
    conn = get_connection()
    search_pattern = f"%{search_term}%"

    # Validação para segurança
    if sort_by not in VALID_SORT_COLUMNS:
        sort_by = "id"
    if sort_order.upper() not in ["ASC", "DESC"]:
        sort_order = "DESC"

    query = """
        SELECT * FROM registros
        WHERE instituicao LIKE ? OR disciplina LIKE ? OR atividade LIKE ? OR descricao LIKE ?
        ORDER BY {} {}
        LIMIT ? OFFSET ?
    """.format(sort_by, sort_order)
    params = (search_pattern, search_pattern, search_pattern, search_pattern, limit, offset)
    df = pd.read_sql_query(query, conn, params=params)
    return df

def search_all_registros(search_term: str) -> pd.DataFrame:
    """Busca todos os registros que correspondem ao termo de busca."""
    conn = get_connection()
    search_pattern = f"%{search_term}%"
    query = """
        SELECT * FROM registros
        WHERE instituicao LIKE ? OR disciplina LIKE ? OR atividade LIKE ? OR descricao LIKE ?
        ORDER BY id DESC
    """
    params = (search_pattern, search_pattern, search_pattern, search_pattern)
    df = pd.read_sql_query(query, conn, params=params)
    return df


def get_all_users_details() -> list:
    """Retorna uma lista de todos os usuários com seus detalhes."""
    conn = get_connection()
    rows = conn.execute("SELECT id, username, role, is_active, email, last_login FROM users ORDER BY username").fetchall()
    return [dict(row) for row in rows]

def get_user_by_email(email: str):
    """Busca um usuário pelo seu e-mail."""
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    return user

def update_user_password(username: str, new_password: str):
    """Atualiza a senha de um usuário."""
    conn = get_connection()
    pwd_context = get_pwd_context()
    new_hashed_password = pwd_context.hash(new_password)
    conn.execute(
        "UPDATE users SET hashed_password = ? WHERE username = ?",
        (new_hashed_password, username)
    )
    conn.commit()

def update_last_login(username: str):
    """Atualiza a data do último login para um usuário."""
    conn = get_connection()
    conn.execute(
        "UPDATE users SET last_login = ? WHERE username = ?",
        (datetime.now(), username)
    )
    conn.commit()

def set_user_active_status(username: str, is_active: bool):
    """Define o status de ativação de um usuário (1 para ativo, 0 para inativo)."""
    conn = get_connection()
    conn.execute(
        "UPDATE users SET is_active = ? WHERE username = ?",
        (1 if is_active else 0, username)
    )
    conn.commit()

def set_remember_token(username: str, token: str):
    """Armazena o hash de um novo token 'lembrar-me' e sua data de expiração."""
    conn = get_connection()
    pwd_context = get_pwd_context()
    token_hash = pwd_context.hash(token)
    expires = datetime.now() + timedelta(days=30)
    conn.execute(
        "UPDATE users SET remember_token_hash = ?, remember_token_expires = ? WHERE username = ?",
        (token_hash, expires, username)
    )
    conn.commit()

def clear_remember_token(username: str):
    """Limpa o token 'lembrar-me' do banco de dados para um usuário."""
    conn = get_connection()
    conn.execute(
        "UPDATE users SET remember_token_hash = NULL, remember_token_expires = NULL WHERE username = ?",
        (username,)
    )
    conn.commit()

def get_user_by_token(token: str):
    """Encontra um usuário ativo pelo seu token 'lembrar-me'."""
    conn = get_connection()
    pwd_context = get_pwd_context()
    users = conn.execute("SELECT * FROM users WHERE remember_token_hash IS NOT NULL AND remember_token_expires > ?", (datetime.now(),)).fetchall()
    for user in users:
        if pwd_context.verify(token, user["remember_token_hash"]):
            return user
    return None

def set_password_reset_token(username: str) -> str:
    """Gera e armazena um token de reset de senha, retornando o token bruto."""
    conn = get_connection()
    pwd_context = get_pwd_context()
    token = secrets.token_urlsafe(32)
    token_hash = pwd_context.hash(token)
    expires = datetime.now() + timedelta(hours=1) # Token expira em 1 hora
    conn.execute(
        "UPDATE users SET password_reset_token = ?, password_reset_expires = ? WHERE username = ?",
        (token_hash, expires, username)
    )
    conn.commit()
    return token

def get_user_by_reset_token(token: str):
    """Encontra um usuário ativo pelo seu token de reset de senha."""
    conn = get_connection()
    pwd_context = get_pwd_context()
    users = conn.execute("SELECT * FROM users WHERE password_reset_token IS NOT NULL AND password_reset_expires > ?", (datetime.now(),)).fetchall()
    for user in users:
        if pwd_context.verify(token, user["password_reset_token"]):
            # Limpa o token após o uso para segurança
            conn.execute("UPDATE users SET password_reset_token = NULL, password_reset_expires = NULL WHERE username = ?", (user["username"],))
            conn.commit()
            return user
    return None