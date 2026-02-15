import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# Configuración de página
st.set_page_config(page_title="Gestor Deportivo Web", layout="wide")

# Conexión a Google Sheets
url = "TU_URL_DE_GOOGLE_SHEETS_AQUI" # <--- PEGA TU URL AQUÍ
conn = st.connection("gsheets", type=GSheetsConnection)

# Título
st.title("🏆 Sistema de Registro Deportivo")

tab_reg, tab_dat = st.tabs(["📝 Registro", "📊 Base de Datos"])

# --- LÓGICA DE DATOS ---
def get_data():
    return conn.read(spreadsheet=url, usecols=[0,1,2,3,4,5], ttl="0")

# --- PESTAÑA REGISTRO ---
with tab_reg:
    st.subheader("Formulario de Inscripción")
    
    # Cargar datos actuales para autocompletar
    df_actual = get_data()
    
    with st.form("registro_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            tipo_doc = st.selectbox("Tipo de Documento", ["Cédula de ciudadanía", "Tarjeta de identidad", "Registro civil", "Pasaporte"])
            id_input = st.text_input("Identificación (Solo números)")
            
        # Autocompletar nombre y celular si existe la ID
        nombre_default = ""
        cel_default = ""
        if id_input and not df_actual.empty:
            match = df_actual[df_actual['identificacion'].astype(str) == id_input]
            if not match.empty:
                nombre_default = match.iloc[-1]['nombre']
                cel_default = match.iloc[-1]['celular']

        with col2:
            nombre = st.text_input("Nombre Completo", value=nombre_default)
            celular = st.text_input("Celular", value=cel_default)
            
        deporte = st.selectbox("Deporte / Disciplina", ["Ultimate", "Rugby", "Futsal", "Baloncesto"])
        
        submit = st.form_submit_button("Guardar Registro")

        if submit:
            if not id_input or not nombre:
                st.error("Identificación y Nombre son obligatorios.")
            else:
                fecha_hoy = datetime.now().strftime("%Y-%m-%d")
                
                # RESTRICCIÓN: Mismo deporte, mismo día, misma ID
                existe = df_actual[
                    (df_actual['identificacion'].astype(str) == id_input) & 
                    (df_actual['deporte'] == deporte) & 
                    (df_actual['fecha'] == fecha_hoy)
                ]
                
                if not existe.empty:
                    st.warning(f"La persona ya está registrada en {deporte} el día de hoy.")
                else:
                    # Crear nueva fila
                    nuevo_registro = pd.DataFrame([{
                        "tipo_doc": tipo_doc,
                        "identificacion": id_input,
                        "nombre": nombre,
                        "deporte": deporte,
                        "celular": celular,
                        "fecha": fecha_hoy
                    }])
                    
                    # Actualizar Google Sheets
                    df_final = pd.concat([df_actual, nuevo_registro], ignore_index=True)
                    conn.update(spreadsheet=url, data=df_final)
                    st.success(f"¡Registro exitoso en {deporte}!")
                    st.balloons()

# --- PESTAÑA DATOS ---
with tab_dat:
    st.subheader("Registros Almacenados")
    
    df_vista = get_data()
    
    if not df_vista.empty:
        # Filtros en barra lateral o arriba
        c1, c2, c3 = st.columns(3)
        with c1:
            f_id = st.text_input("Filtrar por ID")
        with c2:
            f_dep = st.multiselect("Filtrar por Deporte", df_vista['deporte'].unique())
        with c3:
            f_fec = st.text_input("Filtrar por Fecha (AAAA-MM-DD)")

        # Aplicar filtros
        if f_id: df_vista = df_vista[df_vista['identificacion'].astype(str).str.contains(f_id)]
        if f_dep: df_vista = df_vista[df_vista['deporte'].isin(f_dep)]
        if f_fec: df_vista = df_vista[df_vista['fecha'].astype(str).str.contains(f_fec)]

        # Mostrar Tabla (Orden solicitado: tipo_doc, identificacion, nombre, deporte, celular, fecha)
        st.dataframe(df_vista, use_container_width=True)
        
        # Botón de descarga Excel
        csv = df_vista.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Descargar Vista Actual (CSV)", csv, "reporte_deportivo.csv", "text/csv")
    else:
        st.info("No hay datos registrados aún.")
