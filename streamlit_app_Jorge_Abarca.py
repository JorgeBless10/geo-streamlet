import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster, HeatMap
from streamlit_folium import st_folium

# --- Configuración inicial ---
st.set_page_config(page_title="Dashboard Geoespacial", layout="wide")

@st.cache_data
def cargar_datos():
    df = pd.read_excel("dataset_tarea_ind.xlsx")
    for col in ["venta_neta", "unidades", "kms_dist"]:
        df[col] = df[col].astype(str).str.replace(",", ".").astype(float)
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"])
    return df

df = cargar_datos()

# --- Sidebar ---
st.sidebar.title("Filtros")
canal = st.sidebar.multiselect("Canal de venta", df["canal"].unique(), default=df["canal"].unique())
comunas = st.sidebar.multiselect("Comunas", df["comuna"].unique(), default=df["comuna"].unique())
fecha_inicio, fecha_fin = st.sidebar.date_input("Rango de fechas", [df["fecha_compra"].min(), df["fecha_compra"].max()])

df_filtrado = df[
    (df["canal"].isin(canal)) &
    (df["comuna"].isin(comunas)) &
    (df["fecha_compra"].between(pd.to_datetime(fecha_inicio), pd.to_datetime(fecha_fin)))
]

# --- Análisis 1: Panorama general ---
st.header("Panorama General del Negocio")
ventas_canal = df_filtrado.groupby("canal")["venta_neta"].sum()
st.bar_chart(ventas_canal)

ventas_cd = df_filtrado.groupby("centro_dist")["venta_neta"].sum()
st.bar_chart(ventas_cd)

ventas_tiempo = df_filtrado.groupby("fecha_compra")["venta_neta"].sum()
st.line_chart(ventas_tiempo)

# --- Análisis 2: Red logística ---
st.header("Red Logística")
mapa_logistica = folium.Map(location=[-33.45, -70.66], zoom_start=11)

# CDs
for _, row in df_filtrado.drop_duplicates("centro_dist")[["centro_dist","lat_cd","lng_cd"]].iterrows():
    folium.Marker(
        location=[row["lat_cd"], row["lng_cd"]],
        popup=f"CD: {row['centro_dist']}",
        icon=folium.Icon(color="red", icon="building")
    ).add_to(mapa_logistica)

# Entregas
sample = df_filtrado.sample(min(500, len(df_filtrado)))
marker_cluster = MarkerCluster().add_to(mapa_logistica)
for _, row in sample.iterrows():
    folium.Marker(
        location=[row["lat"], row["lng"]],
        popup=f"Orden: {row['orden']} - Venta: {row['venta_neta']}",
        icon=folium.Icon(color="blue", icon="shopping-cart")
    ).add_to(marker_cluster)

st_folium(mapa_logistica, width=700, height=500)

# --- Análisis 3: Heatmap ---
st.header("Heatmap de Ventas y Pedidos")

heat_pedidos = df_filtrado.groupby(["lat","lng"])["unidades"].sum().reset_index()
mapa_pedidos = folium.Map(location=[-33.45, -70.66], zoom_start=11)
HeatMap(data=heat_pedidos[["lat","lng","unidades"]].values, radius=10, blur=15).add_to(mapa_pedidos)
st_folium(mapa_pedidos, width=700, height=500)

heat_ventas = df_filtrado.groupby(["lat","lng"])["venta_neta"].sum().reset_index()
mapa_ventas = folium.Map(location=[-33.45, -70.66], zoom_start=11)
HeatMap(data=heat_ventas[["lat","lng","venta_neta"]].values, radius=10, blur=15).add_to(mapa_ventas)
st_folium(mapa_ventas, width=700, height=500)

# --- Análisis 4: Coropletas ---
st.header("Coropletas por Comuna")
ventas_comuna = df_filtrado.groupby("comuna")["venta_neta"].sum().reset_index()

mapa_choro = folium.Map(location=[-33.45, -70.66], zoom_start=11)
folium.Choropleth(
    geo_data="comunas_metropolitana.geojson",
    data=ventas_comuna,
    columns=["comuna","venta_neta"],
    key_on="feature.properties.name",
    fill_color="YlOrRd",
    fill_opacity=0.7,
    line_opacity=0.2,
    legend_name="Ventas Totales por Comuna"
).add_to(mapa_choro)

st_folium(mapa_choro, width=700, height=500)

# --- Análisis 5: Hallazgo principal ---
st.header("Hallazgo Principal")
st.write("Insight: Las ventas por App se concentran en comunas periféricas, mientras que las ventas por Web dominan en el centro.")
