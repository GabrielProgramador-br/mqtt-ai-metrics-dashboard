import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


DB_PATH = Path("/app/dados_metricas_grupo3/dados_metricas_grupo3.db")


st.set_page_config(
    page_title="Dashboard Métricas IA",
    layout="wide"
)

st.title("Dashboard de Métricas dos Modelos de IA")

st.write("""
Este dashboard compara as métricas dos modelos de IA por cenário.
Os dados são recebidos via MQTT e armazenados na VM.
""")


def carregar_dados_grupo3():
    if not DB_PATH.exists():
        return pd.DataFrame()

    conn = sqlite3.connect(DB_PATH)

    query = """
        SELECT
            id,
            modelo_ia,
            cenario,
            mae,
            rmse,
            mape,
            rrmse,
            bias,
            tempo_inferencia,
            throughput,
            fps,
            memoria,
            parametros,
            tempo_treinamento,
            data_recebimento
        FROM metricas_modelos_grupo3
        ORDER BY id DESC
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    return df


def criar_grafico_barras_com_valores(df_media, metrica):
    df_grafico = df_media.copy()

    df_grafico[metrica] = pd.to_numeric(df_grafico[metrica], errors="coerce")
    df_grafico = df_grafico.dropna(subset=[metrica])

    if df_grafico.empty:
        st.warning(f"Não há dados disponíveis para a métrica {metrica}.")
        return

    valor_minimo = df_grafico[metrica].min()
    valor_maximo = df_grafico[metrica].max()

    if valor_maximo == valor_minimo:
        margem = abs(valor_maximo) * 0.20 if valor_maximo != 0 else 1
    else:
        margem = abs(valor_maximo - valor_minimo) * 0.20

    if valor_minimo < 0:
        dominio_y = [valor_minimo - margem, valor_maximo + margem]
    else:
        dominio_y = [0, valor_maximo + margem]

    grafico_barras = alt.Chart(df_grafico).mark_bar().encode(
        x=alt.X(
            "modelo_ia:N",
            title="Modelo de IA",
            sort=None,
            axis=alt.Axis(labelAngle=0)
        ),
        y=alt.Y(
            f"{metrica}:Q",
            title=metrica.upper(),
            scale=alt.Scale(domain=dominio_y)
        ),
        tooltip=[
            alt.Tooltip("modelo_ia:N", title="Modelo"),
            alt.Tooltip("cenario:N", title="Cenário"),
            alt.Tooltip(f"{metrica}:Q", title=metrica.upper(), format=".4f")
        ]
    )

    texto_valores = alt.Chart(df_grafico).mark_text(
        align="center",
        baseline="bottom",
        dy=-8,
        fontSize=13,
        fontWeight="bold",
        color="white"
    ).encode(
        x=alt.X("modelo_ia:N", sort=None),
        y=alt.Y(f"{metrica}:Q"),
        text=alt.Text(f"{metrica}:Q", format=".4f")
    )

    grafico_final = (
        grafico_barras + texto_valores
    ).properties(
        height=350
    )

    st.altair_chart(grafico_final, use_container_width=True)


df = carregar_dados_grupo3()

if df.empty:
    st.warning("Ainda não há dados recebidos via MQTT.")
    st.stop()


st.subheader("Dados recebidos")
st.dataframe(df, use_container_width=True)


st.sidebar.header("Filtros")

cenarios_disponiveis = sorted(df["cenario"].dropna().unique())
modelos_disponiveis = sorted(df["modelo_ia"].dropna().unique())

cenarios_selecionados = st.sidebar.multiselect(
    "Selecionar cenário",
    options=cenarios_disponiveis,
    default=cenarios_disponiveis
)

modelos_selecionados = st.sidebar.multiselect(
    "Selecionar modelo de IA",
    options=modelos_disponiveis,
    default=modelos_disponiveis
)

df_filtrado = df[
    (df["cenario"].isin(cenarios_selecionados)) &
    (df["modelo_ia"].isin(modelos_selecionados))
]

if df_filtrado.empty:
    st.warning("Nenhum dado encontrado para os filtros selecionados.")
    st.stop()


metricas_preditivas = [
    "mae",
    "rmse",
    "mape",
    "rrmse",
    "bias"
]

metricas_computacionais = [
    "tempo_inferencia",
    "throughput",
    "fps",
    "memoria",
    "parametros",
    "tempo_treinamento"
]

metricas_todas = metricas_preditivas + metricas_computacionais


st.subheader("Comparação por cenário")

for cenario in sorted(df_filtrado["cenario"].unique()):
    st.markdown(f"## {cenario}")

    df_cenario = df_filtrado[df_filtrado["cenario"] == cenario].copy()

    df_media = (
        df_cenario
        .groupby("modelo_ia", as_index=False)[metricas_todas]
        .mean()
    )

    df_media["cenario"] = cenario

    st.markdown("### Média das métricas por modelo")
    st.dataframe(df_media, use_container_width=True)

    st.markdown("### Desempenho preditivo")

    for metrica in metricas_preditivas:
        st.markdown(f"#### {metrica.upper()} por modelo")
        criar_grafico_barras_com_valores(df_media, metrica)

    st.markdown("### Eficiência computacional")

    for metrica in metricas_computacionais:
        st.markdown(f"#### {metrica.upper()} por modelo")
        criar_grafico_barras_com_valores(df_media, metrica)
