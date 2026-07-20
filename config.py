import toml
import streamlit as st
from pathlib import Path

CONFIG_FILE = Path("config.toml")

DEFAULT_CONFIG = {
    "database": {
        "db_file": "cardpoint.db"
    }
}

@st.cache_resource
def load_config() -> dict:
    """Carrega a configuração do arquivo config.toml. Se não existir, cria com valores padrão."""
    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    
    with open(CONFIG_FILE, "r") as f:
        return toml.load(f)

def save_config(config: dict):
    """Salva o dicionário de configuração no arquivo config.toml."""
    with open(CONFIG_FILE, "w") as f:
        toml.dump(config, f)

def get_db_file() -> str:
    """Retorna o nome do arquivo do banco de dados da configuração."""
    config = load_config()
    return config.get("database", {}).get("db_file", "cardpoint.db")