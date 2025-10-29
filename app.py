import streamlit as st
import requests
import pandas as pd
from datetime import date

st.set_page_config(
    page_title="Consulta de Pagamento de Fornecedores",
    page_icon="💰",
    layout="wide"
)

def consultar_api(params):
    """Faz a requisição GET na API com os parâmetros fornecidos."""
    api_url = "https://transparencia.api.ro.gov.br/api/v1/pagamento-fornecedor"
    try:
        response = requests.get(api_url, params=params, timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Erro ao consultar a API. Status Code: {response.status_code}")
            st.json(response.text)
            return None
    except requests.exceptions.RequestException as e:
        st.error(f"Erro de conexão: {e}")
        return None

def consultar_todas_as_paginas(base_params):
    """Itera sobre a paginação da API para buscar todos os resultados."""
    all_results = []
    params = base_params.copy()
    params['Page'] = 1
    params['PageSize'] = 100 
    
    first_page_data = consultar_api(params)
    
    if not first_page_data or not first_page_data.get("resultados"):
        return []

    all_results.extend(first_page_data["resultados"])
    total_paginas = first_page_data.get("totalDePaginas", 1)

    if total_paginas > 1:
        progress_bar = st.progress(0, text="Buscando páginas...")
        for page_num in range(2, total_paginas + 1):
            params['Page'] = page_num
            page_data = consultar_api(params)
            if page_data and page_data.get("resultados"):
                all_results.extend(page_data["resultados"])
            
            progress_text = f"Buscando página {page_num} de {total_paginas}..."
            progress_bar.progress(page_num / total_paginas, text=progress_text)
        progress_bar.empty()

    return all_results

st.title("💰 Consulta de Pagamento de Fornecedores")
st.markdown("Interface para consultar a API de Pagamentos do Portal da Transparência de Rondônia.")

st.sidebar.header("Filtros da Consulta")
data_inicial = st.sidebar.date_input("Data Inicial", value=date(2022, 1, 1))
data_final = st.sidebar.date_input("Data Final", value=date(2022, 12, 31))

st.sidebar.markdown("#### Filtros Opcionais")
credor = st.sidebar.text_input("Nome do Credor")
doc_credor = st.sidebar.text_input(
    "Documento do Credor (CNPJ/CPF)", 
    help="Digite apenas os números, sem pontos, barras ou traços."
)
unidade_gestora = st.sidebar.text_input("Unidade Gestora")
buscar = st.sidebar.text_input("Termo de Busca Livre")

st.sidebar.markdown("---")
debug_mode = st.sidebar.checkbox(
    "Ativar Modo Debug", 
    help="Exibe os dados brutos recebidos da API antes de qualquer formatação."
)

if st.sidebar.button("Consultar"):
    if data_inicial > data_final:
        st.error("Erro: A Data Inicial não pode ser maior que a Data Final.")
    else:
        base_params = {
            "DataInicial": data_inicial.strftime("%Y-%m-%d"),
            "DataFinal": data_final.strftime("%Y-%m-%d"),
            "Credor": credor,
            "DocCredor": doc_credor,
            "UnidadeGestora": unidade_gestora,
            "Buscar": buscar,
        }
        base_params = {k: v for k, v in base_params.items() if v}

        with st.spinner("Buscando dados em todas as páginas... Isso pode levar um momento."):
            todos_os_resultados = consultar_todas_as_paginas(base_params)

        if todos_os_resultados:
            st.success(f"{len(todos_os_resultados)} registros encontrados em todas as páginas!")

            if debug_mode:
                st.subheader("🔍 Dados Brutos (Debug)")
                st.info("Abaixo estão os dados originais recebidos da API, antes de qualquer formatação ou conversão.")
                with st.expander("Clique para expandir/recolher os dados brutos (JSON)"):
                    st.json(todos_os_resultados)

            st.subheader("Resultados da Consulta (Tabela Formatada)")
            
            df = pd.DataFrame(todos_os_resultados)
            
            if 'valorPagamento' in df.columns:
                df['valorPagamento'] = pd.to_numeric(df['valorPagamento'], errors='coerce').fillna(0)
            if 'dataDocumento' in df.columns:
                df['dataDocumento'] = pd.to_datetime(df['dataDocumento'], errors='coerce').dt.strftime('%d/%m/%Y')
            
            st.dataframe(df)
            
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
               label="Baixar resultados em CSV",
               data=csv,
               file_name='pagamento_fornecedores_completo.csv',
               mime='text/csv',
            )
        else:
            st.warning("Nenhum resultado encontrado para os filtros informados.")
else:
    st.info("Preencha os filtros na barra lateral e clique em 'Consultar' para buscar os dados.")