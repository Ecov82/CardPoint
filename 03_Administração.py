import streamlit as st
import pandas as pd
import io
import altair as alt
from database import get_all_registros, delete_registro, update_registro_descricao, add_item_dimensao, delete_item_dimensao, get_instituicoes, get_atividades, get_disciplinas, add_log_entry, get_all_users, add_user, update_user_password, set_user_active_status, get_user, get_all_users_details, get_registros_count, get_registro_by_id, search_registros_count, search_registros_paginated, search_all_registros, get_registros_paginated, get_registros_summary_by_month
from auth import check_password, is_admin

st.subheader("Gerenciar Registros")

if check_password():
    if not is_admin():
        st.error("🚫 Acesso negado. Você não tem permissão para acessar esta página.")
        st.stop()

    # Inicializa o estado da sessão para os filtros se não existirem
    if 'admin_search_term' not in st.session_state:
        st.session_state.admin_search_term = ""
    if 'admin_sort_column' not in st.session_state:
        st.session_state.admin_sort_column = "id"
    if 'admin_sort_order' not in st.session_state:
        st.session_state.admin_sort_order = "DESC"

    with st.expander("Resumo de Atividade Mensal", expanded=True):
        summary_df = get_registros_summary_by_month()
        if summary_df.empty:
            st.info("Nenhum registro para exibir no resumo.")
        else:
            # Cria uma coluna 'periodo' para o eixo X do gráfico
            summary_df['periodo'] = pd.to_datetime(summary_df['ano'].astype(str) + '-' + summary_df['mes'].astype(str) + '-01').strftime('%Y-%m')
            
            chart = alt.Chart(summary_df).mark_bar().encode(
                x=alt.X('periodo:O', title='Mês', sort=None),
                y=alt.Y('total_registros:Q', title='Total de Registros'),
                tooltip=[
                    alt.Tooltip('periodo', title='Período'),
                    alt.Tooltip('total_registros', title='Nº de Registros')
                ]
            ).properties(
                title="Total de Registros por Mês"
            ).interactive()
            st.altair_chart(chart, use_container_width=True)

    with st.expander("Gerenciar Opções de Filtro", expanded=False):
        st.write("#### Adicionar Novas Opções")
        col_add1, col_add2, col_add3 = st.columns(3)
        with col_add1:
            nova_instituicao = st.text_input("Nova Instituição", key="nova_instituicao")
            if st.button("Adicionar Instituição"):
                if nova_instituicao:
                    add_item_dimensao("dim_instituicao", nova_instituicao)
                    add_log_entry(st.session_state.get("username_logged", "admin"), "Adição de Instituição", f"Nome: {nova_instituicao}")
                    st.success(f"Instituição '{nova_instituicao}' adicionada!")
                    st.rerun()
        with col_add2:
            nova_atividade = st.text_input("Nova Atividade", key="nova_atividade")
            if st.button("Adicionar Atividade"):
                if nova_atividade:
                    add_item_dimensao("dim_atividade", nova_atividade)
                    add_log_entry(st.session_state.get("username_logged", "admin"), "Adição de Atividade", f"Nome: {nova_atividade}")
                    st.success(f"Atividade '{nova_atividade}' adicionada!")
                    st.rerun()
        with col_add3:
            nova_disciplina = st.text_input("Nova Disciplina", key="nova_disciplina")
            if st.button("Adicionar Disciplina"):
                if nova_disciplina:
                    add_item_dimensao("dim_disciplina", nova_disciplina)
                    add_log_entry(st.session_state.get("username_logged", "admin"), "Adição de Disciplina", f"Nome: {nova_disciplina}")
                    st.success(f"Disciplina '{nova_disciplina}' adicionada!")
                    st.rerun()

        st.divider()
        st.write("#### Excluir Opções Existentes")
        col_del1, col_del2, col_del3 = st.columns(3)
        with col_del1:
            instituicao_del = st.selectbox("Instituição a excluir", get_instituicoes(), index=None, placeholder="Selecione...")
            if st.button("Excluir Instituição", type="primary", key="del_inst"):
                if instituicao_del:
                    erro = delete_item_dimensao("dim_instituicao", instituicao_del)
                    if erro:
                        st.error(erro)
                    else:
                        add_log_entry(st.session_state.get("username_logged", "admin"), "Exclusão de Instituição", f"Nome: {instituicao_del}")
                        st.success(f"Instituição '{instituicao_del}' excluída!")
                        st.rerun()
        with col_del2:
            atividade_del = st.selectbox("Atividade a excluir", get_atividades(), index=None, placeholder="Selecione...")
            if st.button("Excluir Atividade", type="primary", key="del_ativ"):
                if atividade_del:
                    erro = delete_item_dimensao("dim_atividade", atividade_del)
                    if erro:
                        st.error(erro)
                    else:
                        add_log_entry(st.session_state.get("username_logged", "admin"), "Exclusão de Atividade", f"Nome: {atividade_del}")
                        st.success(f"Atividade '{atividade_del}' excluída!")
                        st.rerun()
        with col_del3:
            disciplina_del = st.selectbox("Disciplina a excluir", get_disciplinas(), index=None, placeholder="Selecione...")
            if st.button("Excluir Disciplina", type="primary", key="del_disc"):
                if disciplina_del:
                    erro = delete_item_dimensao("dim_disciplina", disciplina_del)
                    if erro:
                        st.error(erro)
                    else:
                        add_log_entry(st.session_state.get("username_logged", "admin"), "Exclusão de Disciplina", f"Nome: {disciplina_del}")
                        st.success(f"Disciplina '{disciplina_del}' excluída!")
                        st.rerun()

    st.divider()

    with st.expander("Visão Geral dos Usuários", expanded=True):
        all_users_data = get_all_users_details()
        if not all_users_data:
            st.info("Nenhum usuário cadastrado.")
        else:
            df_users = pd.DataFrame(all_users_data)
            df_users["is_active"] = df_users["is_active"].apply(lambda x: "✅ Ativo" if x == 1 else "❌ Inativo")
            st.dataframe(
                df_users,
                column_map={
                    "username": "Usuário", "role": "Papel", "is_active": "Status",
                    "email": "E-mail", "last_login": "Último Login"
                },
                column_order=("username", "role", "is_active", "email", "last_login"),
                hide_index=True, use_container_width=True
            )

    with st.expander("Gerenciar Usuários", expanded=False):
        st.write("#### Adicionar Novo Usuário")
        with st.form("add_user_form", clear_on_submit=True):
            new_username = st.text_input("Nome do Novo Usuário", key="add_user_username")
            new_user_email = st.text_input("E-mail do Novo Usuário", key="add_user_email")
            new_user_password = st.text_input("Senha Temporária", type="password", key="add_user_pass")
            new_user_role = st.selectbox("Papel (Role)", ["viewer", "admin"], key="add_user_role")
            
            if st.form_submit_button("Adicionar Usuário"):
                if new_username and new_user_password:
                    add_user(new_username, new_user_password, new_user_role, new_user_email)
                    add_log_entry(st.session_state.get("username_logged"), "Criação de Usuário", f"Usuário '{new_username}' criado com o papel '{new_user_role}'.")
                    st.success(f"Usuário '{new_username}' adicionado com sucesso!")
                else:
                    st.error("Nome de usuário e senha são obrigatórios.")

        st.divider()
        st.write("#### Resetar Senha de Usuário")
        
        # Calcula a lista de usuários a gerenciar uma única vez
        admin_user = st.session_state.get("username_logged")
        users_to_manage = [user for user in get_all_users() if user != admin_user]

        if not users_to_manage:
            st.info("Nenhum outro usuário cadastrado para gerenciar.", icon="ℹ️")
        else:
            user_to_reset = st.selectbox("Selecione o usuário", users_to_manage, index=None, placeholder="Selecione...")
            new_password_for_user = st.text_input("Nova senha para o usuário", type="password", key="admin_reset_pwd")

            if st.button("Resetar Senha", type="primary"):
                if user_to_reset and new_password_for_user:
                    update_user_password(user_to_reset, new_password_for_user)
                    add_log_entry(admin_user, "Reset de Senha", f"Senha do usuário '{user_to_reset}' foi resetada.")
                    st.success(f"Senha do usuário '{user_to_reset}' foi alterada com sucesso!")
                else:
                    st.warning("Selecione um usuário e digite a nova senha.")

        st.divider()
        st.write("#### Ativar/Desativar Usuário")

        if not users_to_manage:
            pass  # A mensagem já foi exibida na seção anterior
        else:
            user_to_toggle = st.selectbox("Selecione o usuário para gerenciar", users_to_manage, index=None, placeholder="Selecione...", key="toggle_user")
            if user_to_toggle:
                user_data = get_user(user_to_toggle)
                is_active = user_data["is_active"] == 1
                status_text = "Ativo" if is_active else "Inativo"
                st.write(f"Status atual de **{user_to_toggle}**: {status_text}")

                col_toggle1, col_toggle2 = st.columns(2)
                with col_toggle1:
                    if st.button("Desativar Usuário", disabled=not is_active, use_container_width=True):
                        set_user_active_status(user_to_toggle, False)
                        add_log_entry(admin_user, "Desativação de Usuário", f"Usuário '{user_to_toggle}' foi desativado.")
                        st.success(f"Usuário '{user_to_toggle}' desativado.")
                        st.rerun()
                with col_toggle2:
                    if st.button("Ativar Usuário", disabled=is_active, use_container_width=True):
                        set_user_active_status(user_to_toggle, True)
                        add_log_entry(admin_user, "Ativação de Usuário", f"Usuário '{user_to_toggle}' foi ativado.")
                        st.success(f"Usuário '{user_to_toggle}' ativado.")
                        st.rerun()

    st.divider()
    st.subheader("Gerenciar Registros de Horas")

    # --- BARRA DE PESQUISA ---
    st.session_state.admin_search_term = st.text_input(
        "Pesquisar nos registros (instituição, disciplina, atividade, descrição)",
        value=st.session_state.admin_search_term,
        placeholder="Digite para buscar..."
    )

    # --- CONTROLES DE ORDENAÇÃO ---
    col_sort1, col_sort2, col_sort3 = st.columns([2, 2, 1])
    with col_sort1:
        sort_options = ["id", "data", "instituicao", "atividade", "horas"]
        st.session_state.admin_sort_column = st.selectbox(
            "Ordenar por",
            options=sort_options,
            index=sort_options.index(st.session_state.admin_sort_column)
        )
    with col_sort2:
        order_options = ["DESC", "ASC"]
        st.session_state.admin_sort_order = st.selectbox(
            "Ordem",
            options=order_options,
            index=order_options.index(st.session_state.admin_sort_order)
        )
    with col_sort3:
        st.write("") # Espaçador para alinhamento vertical
        if st.button("Limpar Filtros", use_container_width=True):
            st.session_state.admin_search_term = ""
            st.session_state.admin_sort_column = "id"
            st.session_state.admin_sort_order = "DESC"
            st.rerun()

    search_term = st.session_state.admin_search_term
    if search_term:
        total_registros = search_registros_count(search_term)
    else:
        total_registros = get_registros_count()

    if total_registros == 0:
        st.info("Nenhum registro encontrado para os critérios de busca.")
    else:
        # --- LÓGICA DE PAGINAÇÃO ---
        page_size = 20
        total_pages = (total_registros // page_size) + (1 if total_registros % page_size > 0 else 0)

        page_number = 1
        if total_pages > 1:
            page_number = st.number_input(
                label=f"Página (de 1 a {total_pages})", min_value=1, max_value=total_pages, value=1,
                help=f"Mostrando {page_size} registros por página."
            )
        
        offset = (page_number - 1) * page_size
        
        # Busca os registros com base na pesquisa e paginação
        if search_term:
            df_page = search_registros_paginated(search_term, page_size, offset, st.session_state.admin_sort_column, st.session_state.admin_sort_order)
        else:
            # Busca paginada padrão
            df_page = get_registros_paginated(page_size, offset, st.session_state.admin_sort_column, st.session_state.admin_sort_order)
        
        st.dataframe(df_page, use_container_width=True, hide_index=True)
        st.caption(f"Mostrando registros {(offset + 1)} a {min(offset + page_size, total_registros)} de {total_registros}")

        # --- BOTÕES DE EXPORTAÇÃO DOS RESULTADOS DA PESQUISA ---
        if search_term:
            st.write("#### Exportar Resultados da Pesquisa")
            df_search_full = search_all_registros(search_term)
            
            col_exp1, col_exp2 = st.columns(2)
            with col_exp1:
                col_exp1.download_button(
                    "Exportar CSV", data=df_search_full.to_csv(index=False).encode("utf-8"),
                    file_name="CardPoint_Pesquisa.csv", mime="text/csv"
                )
            with col_exp2:
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df_search_full.to_excel(writer, index=False)
                col_exp2.download_button(
                    label="Exportar Excel", data=output.getvalue(), file_name="CardPoint_Pesquisa.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        st.divider()

        col_adm1, col_adm2 = st.columns(2)

        with col_adm1:
            st.write("### Excluir")
            id_excluir = st.number_input("Digite o ID do registro para excluir", min_value=1, step=1, key="del_id")
            confirmar = st.checkbox("Confirmo a exclusão definitiva")
            
            if st.button("Excluir Registro", type="primary"):
                if confirmar:
                    delete_registro(id_excluir)
                    add_log_entry(st.session_state.get("username_logged", "admin"), "Exclusão de Registro", f"ID: {id_excluir}")
                    st.success(f"Registro {id_excluir} removido!")
                    st.rerun()
                else:
                    st.warning("Marque a confirmação para excluir.")

        with col_adm2:
            st.write("### Editar Descrição")
            id_editar = st.number_input("Digite o ID do registro para editar", min_value=1, step=1, key="edit_id")
            
            registro_para_editar = None
            if id_editar:
                registro_para_editar = get_registro_by_id(id_editar)

            if registro_para_editar:
                nova_desc = st.text_area("Nova Descrição", value=registro_para_editar["descricao"], key=f"desc_{id_editar}")
                if st.button("Atualizar"):
                    update_registro_descricao(id_editar, nova_desc)
                    add_log_entry(st.session_state.get("username_logged", "admin"), "Edição de Descrição", f"ID do Registro: {id_editar}")
                    st.success("Descrição atualizada!")
                    st.rerun()
            elif id_editar:
                st.warning(f"Registro com ID {id_editar} não encontrado.")