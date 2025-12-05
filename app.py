import streamlit as st
import pandas as pd
import numpy as np
import numpy_financial as npf
import io
import os
from PIL import Image

# Importamos la autenticación y base de datos
import auth
from database import init_db

# =======================================================
# 1. CONFIGURACIÓN INICIAL
# =======================================================
st.set_page_config(page_title="CreditHouse", layout="wide")
init_db()

# Estilos CSS
st.markdown(""" 
    <style>
    .main-header { font-size: 2.2rem; font-weight: bold; color: #1f77b4; text-align: center; margin-bottom: 1.5rem; }
    .metric-card { background-color: #f0f2f6; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #1f77b4; }
    .big-metric { font-size: 1.5rem; font-weight: bold; color: #2e7d32; }
    </style>
""", unsafe_allow_html=True)

# =======================================================
# 2. SEGURIDAD Y NAVEGACIÓN
# =======================================================
auth.authenticate()

if "current_page" not in st.session_state:
    st.session_state["current_page"] = "Inicio"

def navigate_to(page):
    st.session_state["current_page"] = page

# =======================================================
# 3. BARRA LATERAL
# =======================================================
with st.sidebar:
    if os.path.exists("assets/logo.png"):
        st.image("assets/logo.png", use_container_width=True)
    
    st.markdown("### Menú Principal")
    if st.button("🏠 Inicio", use_container_width=True): navigate_to("Inicio")
    if st.button("👤 Mi Perfil", use_container_width=True): navigate_to("Perfil")
    if st.button("🧮 Simulador Hipotecario", use_container_width=True): navigate_to("Simulador")
    if st.button("👥 Clientes", use_container_width=True): navigate_to("Clientes")

# =======================================================
# 4. PÁGINAS
# =======================================================

def page_inicio():
    st.title("Bienvenido a CreditHouse")
    st.markdown("### Herramienta de Gestión Financiera y Simulador Hipotecario")
    st.info("👈 Selecciona **Simulador Hipotecario** en el menú para comenzar.")
    
    col1, col2, col3 = st.columns(3)
    def safe_image(path, caption):
        if os.path.exists(path): st.image(path, caption=caption, width=150)
        else: st.markdown(f"**{caption}**")

    with col1: safe_image("assets/bcp.png", "BCP")
    with col2: safe_image("assets/bbva.png", "BBVA")
    with col3: safe_image("assets/scotiabank.png", "Scotiabank")

def page_perfil():
    st.title("Mi Perfil")
    st.write(f"**Nombre:** {st.session_state.get('nombre', '')}")
    st.write(f"**Usuario:** {st.session_state.get('username', '')}")
    st.write(f"**Rol:** {st.session_state.get('rol', 'Usuario')}")

def page_clientes():
    st.title("Gestión de Clientes")
    st.info("Módulo de clientes en construcción.")

def page_simulador():
    st.markdown('<p class="main-header">Simulador Hipotecario - Nuevo Crédito Mi Vivienda</p>', unsafe_allow_html=True)

    # --- CONFIGURACIÓN DE BANCOS (Actualizada con tus reglas) ---
    # cuota_inicial_min_base: Es el % mínimo que acepta el banco. 
    # BBVA tiene 10.0 porque es conservador. Los demás 7.5 (que subirá a 10 si el valor de vivienda es alto).
    BANCOS_CONFIG = {
        "BCP": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 488800, 
            "cuota_inicial_min_base": 7.5, 
            "plazo_min": 60, "plazo_max": 300, 
            "tasa_min": 7.49, "tasa_max": 9.99, 
            "seguro_desgravamen": 0.055, "seguro_riesgo": 0.028, "costos_iniciales": 1500, "portes": 25, 
            "descripcion": "Tasas 7.49% - 9.99% | CI desde 7.5%" 
        },
        "BBVA": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 450000, 
            "cuota_inicial_min_base": 10.0,  # BBVA SIEMPRE 10%
            "plazo_min": 84, "plazo_max": 300, 
            "tasa_min": 7.90, "tasa_max": 10.50, 
            "seguro_desgravamen": 0.060, "seguro_riesgo": 0.030, "costos_iniciales": 1800, "portes": 30, 
            "descripcion": "Tasas 7.90% - 10.50% | CI Mínima 10% (Política Conservadora)" 
        },
        "Interbank": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 488800, 
            "cuota_inicial_min_base": 7.5, 
            "plazo_min": 60, "plazo_max": 300, 
            "tasa_min": 7.99, "tasa_max": 10.99, 
            "seguro_desgravamen": 0.058, "seguro_riesgo": 0.029, "costos_iniciales": 1600, "portes": 28, 
            "descripcion": "Tasas 7.99% - 10.99% | CI desde 7.5%" 
        },
        "Scotiabank": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 488800, 
            "cuota_inicial_min_base": 7.5, 
            "plazo_min": 60, "plazo_max": 300, 
            "tasa_min": 7.75, "tasa_max": 10.25, 
            "seguro_desgravamen": 0.056, "seguro_riesgo": 0.027, "costos_iniciales": 1700, "portes": 26, 
            "descripcion": "Tasas 7.75% - 10.25% | CI desde 7.5%" 
        },
        "Banco de la Nación": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 362100, # LÍMITE ESTRICTO
            "cuota_inicial_min_base": 10.0, # Generalmente piden 10%
            "plazo_min": 60, "plazo_max": 240, 
            "tasa_min": 6.99, "tasa_max": 8.99, 
            "seguro_desgravamen": 0.050, "seguro_riesgo": 0.025, "costos_iniciales": 1200, "portes": 20, 
            "descripcion": "Tasas 6.99% - 8.99% | Max valor vivienda S/ 362,100" 
        },
        "Mibanco": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 362100, 
            "cuota_inicial_min_base": 10.0, 
            "plazo_min": 60, "plazo_max": 240, 
            "tasa_min": 8.50, "tasa_max": 11.50, 
            "seguro_desgravamen": 0.062, "seguro_riesgo": 0.032, "costos_iniciales": 1400, "portes": 22, 
            "descripcion": "Tasas 8.50% - 11.50%" 
        },
        "Otro banco": { 
            "valor_vivienda_min": 68800, "valor_vivienda_max": 488800, 
            "cuota_inicial_min_base": 7.5, 
            "plazo_min": 60, "plazo_max": 300, 
            "tasa_min": 7.50, "tasa_max": 11.50, 
            "seguro_desgravamen": 0.055, "seguro_riesgo": 0.028, "costos_iniciales": 1500, "portes": 25, 
            "descripcion": "Condiciones referenciales MiVivienda" 
        }
    }

    # Helpers
    def df_to_excel_bytes(df):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Cronograma')
        output.seek(0)
        return output.getvalue()

    def calcular_bbp(valor_vivienda_soles):
        if 68800 <= valor_vivienda_soles < 98100: return 27400.0
        elif 98100 <= valor_vivienda_soles < 146900: return 22800.0
        elif 146900 <= valor_vivienda_soles < 244600: return 20900.0
        elif 244600 <= valor_vivienda_soles <= 362100: return 7800.0
        return 0.0

    # Estados
    if 'banco_selected' not in st.session_state: st.session_state.banco_selected = None
    if 'moneda' not in st.session_state: st.session_state.moneda = None
    if 'incluye_bono' not in st.session_state: st.session_state.incluye_bono = None
    if 'tipo_tasa' not in st.session_state: st.session_state.tipo_tasa = None
    if 'tipo_pg' not in st.session_state: st.session_state.tipo_pg = None

    # --- UI INPUTS ---
    st.subheader("🏦 Selección de Entidad Financiera")
    col_banco1, col_banco2 = st.columns([2, 1])
    with col_banco1:
        banco_options = ["Seleccionar..."] + list(BANCOS_CONFIG.keys())
        banco_index = 0 if st.session_state.banco_selected is None else banco_options.index(st.session_state.banco_selected)
        banco = st.selectbox("Seleccione el banco", banco_options, index=banco_index)
        if banco != "Seleccionar...": st.session_state.banco_selected = banco
    
    with col_banco2:
        if st.session_state.banco_selected and st.session_state.banco_selected != "Seleccionar...":
            config = BANCOS_CONFIG[st.session_state.banco_selected]
            st.info(f"📊 {config['descripcion']}")

    if st.session_state.banco_selected and st.session_state.banco_selected != "Seleccionar...":
        config_banco = BANCOS_CONFIG[st.session_state.banco_selected]
        
        st.divider()
        st.subheader("📋 Datos del Préstamo")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            moneda = st.selectbox("Moneda", ["Seleccionar...", "PEN", "USD"], index=0 if st.session_state.moneda is None else ["Seleccionar...", "PEN", "USD"].index(st.session_state.moneda))
            if moneda != "Seleccionar...": st.session_state.moneda = moneda
        
        tipo_cambio = 1.0
        V = None
        V_soles = 0

        if st.session_state.moneda == "USD":
            with col2: tipo_cambio = st.number_input("Tipo de cambio", min_value=1.00, step=0.01, value=None, placeholder="Ej: 3.75")
        
        with col3:
            if st.session_state.moneda == "USD":
                V = st.number_input("Valor vivienda (USD)", min_value=0.0, step=100.0, value=None)
                if V and tipo_cambio: V_soles = V * tipo_cambio
            elif st.session_state.moneda == "PEN":
                V = st.number_input("Valor vivienda (S/)", min_value=0.0, step=1000.0, value=None)
                if V: V_soles = V
        
        # === CÁLCULO DINÁMICO DE CUOTA INICIAL MÍNIMA ===
        min_ci_calculada = 10.0 # Valor por defecto seguro
        msg_validacion_ci = ""
        
        if V_soles > 0:
            # Regla 1: Normativa MiVivienda
            if V_soles <= 244600:
                ci_normativa = 7.5
            else:
                ci_normativa = 10.0
            
            # Regla 2: Política del Banco (BBVA siempre pide 10% minimo)
            # Tomamos el mayor valor entre la normativa y lo que pide el banco base
            min_ci_calculada = max(ci_normativa, config_banco["cuota_inicial_min_base"])
            
            msg_validacion_ci = f"Mínimo requerido: {min_ci_calculada}%"

        with col4:
            if V_soles > 0: 
                st.metric("Valor en Soles (Ref)", f"S/ {V_soles:,.2f}")
                
                # VALIDACIÓN RANGO VIVIENDA
                min_permitido = config_banco["valor_vivienda_min"]
                max_permitido = config_banco["valor_vivienda_max"]
                
                if V_soles < min_permitido:
                    st.error(f"❌ Mínimo banco: S/ {min_permitido:,.0f}")
                elif V_soles > max_permitido:
                    st.error(f"❌ Máximo banco: S/ {max_permitido:,.0f}")
                else:
                    if V_soles > 362100:
                        st.warning("⚠️ Valor > S/ 362,100: No aplica Bono BBP")
                    else:
                        st.success("✅ Rango válido y aplica BBP")

        col5, col6 = st.columns(2)
        with col5:
            # El placeholder y la ayuda muestran el cálculo dinámico
            CI = st.number_input(
                f"Cuota inicial (%)", 
                min_value=0.0, max_value=90.0, step=0.5, value=None,
                help=f"Según el valor de la vivienda y el banco, {msg_validacion_ci}",
                placeholder=msg_validacion_ci if msg_validacion_ci else "Ej: 10"
            )
            if CI is not None and V_soles > 0:
                if CI < min_ci_calculada:
                    st.error(f"❌ La cuota inicial mínima para este monto/banco es {min_ci_calculada}%")
                else:
                    st.success(f"✅ Cuota válida (Financias {100-CI}%)")

        with col6:
            n_meses = st.number_input(f"Plazo (meses) - Máx: {config_banco['plazo_max']}", min_value=0, step=12, value=None)

        st.divider()
        st.subheader("Configuración de Tasa")
        col_t1, col_t2, col_t3 = st.columns(3)
        with col_t1:
            st.session_state.tipo_tasa = st.selectbox("Tipo Tasa", ["Seleccionar...", "TN", "TE"], key="tt")
        with col_t2:
            tasa = st.number_input("Valor Tasa (%)", min_value=0.0, max_value=100.0, step=0.1, value=None, placeholder=f"Ref: {config_banco['tasa_min']}-{config_banco['tasa_max']}%")
        with col_t3:
            freq = None
            plazo_tasa = None
            if st.session_state.tipo_tasa == "TN": freq = st.selectbox("Frecuencia (TN)", ["Seleccionar...", "Mensual", "Anual"])
            elif st.session_state.tipo_tasa == "TE": plazo_tasa = st.selectbox("Plazo (TE)", ["Seleccionar...", "Mensual", "Anual"])

        st.divider()
        st.subheader("Bonos")
        # Lógica Bono BBP: Solo si <= 362,100
        aplica_bbp_por_monto = (V_soles > 0 and V_soles <= 362100)
        
        incluye_bono = st.checkbox("¿Incluye bonos MiVivienda?", disabled=not aplica_bbp_por_monto and V_soles > 0)
        
        if not aplica_bbp_por_monto and V_soles > 0:
            st.caption("🚫 El valor de la vivienda excede S/ 362,100. No aplica Bono del Buen Pagador.")

        bono_bbp = 0.0
        bono_verde_monto = 0.0
        
        if incluye_bono and aplica_bbp_por_monto:
            bono_bbp = calcular_bbp(V_soles)
            st.write(f"✅ Bono Buen Pagador: S/ {bono_bbp:,.2f}")
            
            es_verde = st.checkbox("¿Es Vivienda Verde?")
            if es_verde and V_soles:
                bono_verde_monto = V_soles * 0.03 # Asumimos 3% estándar
                st.write(f"✅ Bono Verde (3%): S/ {bono_verde_monto:,.2f}")
        
        total_bonos = bono_bbp + bono_verde_monto

        st.divider()
        st.subheader("Seguros y Costos")
        c1, c2, c3, c4 = st.columns(4)
        with c1: SD = st.number_input("Seg. Desgravamen (%)", min_value=0.0, step=0.001, format="%.3f", value=float(config_banco['seguro_desgravamen']))
        with c2: SR = st.number_input("Seg. Riesgo (%)", min_value=0.0, step=0.001, format="%.3f", value=float(config_banco['seguro_riesgo']))
        with c3: CI_ini = st.number_input("Costos Iniciales (S/)", min_value=0.0, step=100.0, value=float(config_banco['costos_iniciales']))
        with c4: CM = st.number_input("Portes (S/)", min_value=0.0, step=5.0, value=float(config_banco['portes']))

        st.subheader("Periodo de Gracia")
        c_pg1, c_pg2 = st.columns(2)
        with c_pg1: st.session_state.tipo_pg = st.selectbox("Tipo Gracia", ["Sin gracia", "Gracia total", "Gracia parcial"])
        with c_pg2: 
            PG = 0
            if st.session_state.tipo_pg != "Sin gracia":
                PG = st.number_input("Meses de gracia", min_value=0, max_value=12, value=None)
                if PG is None: PG = 0

        # ==================== CALCULO ====================
        if st.button("🧮 Calcular Simulación", type="primary", use_container_width=True):
            if not V or not n_meses or tasa is None or SD is None or SR is None or CI_ini is None or CM is None:
                st.error("⚠️ Complete todos los campos numéricos.")
                return

            # === VALIDACIÓN BLOQUEANTE ===
            min_permitido = config_banco["valor_vivienda_min"]
            max_permitido = config_banco["valor_vivienda_max"]
            
            # 1. Rango de Vivienda
            if V_soles < min_permitido or V_soles > max_permitido:
                st.error(f"❌ ERROR: El valor de la vivienda (S/ {V_soles:,.2f}) está fuera del rango permitido por {st.session_state.banco_selected} (S/ {min_permitido:,.0f} - S/ {max_permitido:,.0f}).")
                return
            
            # 2. Cuota Inicial Mínima
            if CI < min_ci_calculada:
                st.error(f"❌ ERROR: La cuota inicial ingresada ({CI}%) es menor a la permitida ({min_ci_calculada}%) para este valor de vivienda y banco.")
                return

            try:
                V_calc = V_soles
                CI_monto = V_calc * (CI / 100.0)
                P = V_calc - CI_monto - total_bonos
                if P <= 0:
                    st.error("Cuota inicial + bonos cubren todo el crédito.")
                    return

                # Calculo TEM
                if st.session_state.tipo_tasa == "TN":
                    TNA = tasa / 100
                    m = 12 if freq == "Mensual" else 1
                    TEM = ((1 + TNA/m)**(m/12)) - 1 
                else:
                    TE = tasa / 100
                    if plazo_tasa == "Mensual": TEM = TE
                    else: TEM = (1 + TE)**(30/360) - 1

                # Generar Cronograma
                saldo = P
                if st.session_state.tipo_pg == "Gracia total" and PG > 0: saldo = P * (1 + TEM)**PG

                n_amort = n_meses - PG
                cuota_francesa = 0
                if n_amort > 0 and saldo > 0:
                    cuota_francesa = saldo * (TEM * (1+TEM)**n_amort) / ((1+TEM)**n_amort - 1)

                data = []
                saldo_actual = P
                flujos_caja = [] 
                
                # Flujo 0: Recibido neto
                flujo_0 = P - CI_ini 
                tcea_flujos = [flujo_0] 

                for i in range(1, int(n_meses) + 1):
                    interes_cuota = saldo_actual * TEM
                    seg_des = saldo_actual * (SD/100)
                    seg_riesgo = V_calc * (SR/100)
                    amort = 0
                    cuota_base = 0

                    if i <= PG:
                        if st.session_state.tipo_pg == "Gracia total":
                            saldo_actual += interes_cuota
                        elif st.session_state.tipo_pg == "Gracia parcial":
                            cuota_base = interes_cuota
                    else:
                        cuota_base = cuota_francesa
                        amort = cuota_base - interes_cuota
                        saldo_actual -= amort
                    
                    if saldo_actual < 0: saldo_actual = 0
                    cuota_final = cuota_base + seg_des + seg_riesgo + CM
                    
                    data.append([i, interes_cuota, amort, seg_des, seg_riesgo, CM, cuota_final, saldo_actual])
                    
                    tcea_flujos.append(-cuota_final) 

                df = pd.DataFrame(data, columns=["Mes", "Interés", "Amortización", "Seg. Desg.", "Seg. Riesgo", "Portes", "Cuota Total", "Saldo Final"])

                # --- CÁLCULOS FINANCIEROS AVANZADOS ---
                # 1. TIR y TCEA
                try:
                    tir_mensual = npf.irr(tcea_flujos)
                    tcea = (1 + tir_mensual) ** 12 - 1
                except:
                    tir_mensual = 0
                    tcea = 0

                # 2. VAN
                pagos_futuros = [f * -1 for f in tcea_flujos[1:]] 
                van_pagos = npf.npv(TEM, pagos_futuros)
                
                # 3. Total a Pagar
                total_pagado = sum(pagos_futuros) + CI_ini + CI_monto

                # --- MOSTRAR RESULTADOS ---
                st.success("✅ Simulación Exitosa")
                
                col_m1, col_m2, col_m3 = st.columns(3)
                col_m1.metric("Cuota Mensual (Ref)", f"S/ {df['Cuota Total'].iloc[-1]:,.2f}")
                col_m2.metric("Monto Financiado", f"S/ {P:,.2f}")
                col_m3.metric("TEM (Interés puro)", f"{TEM*100:.3f}%")
                
                st.divider()
                st.markdown("### 📈 Indicadores Financieros Reales")
                
                c_fin1, c_fin2, c_fin3, c_fin4 = st.columns(4)
                
                c_fin1.markdown(f"""
                    <div class='metric-card'>
                        <div style='font-size:0.9rem; color:#555;'>TCEA (Anual)</div>
                        <div class='big-metric'>{tcea*100:.2f}%</div>
                        <div style='font-size:0.8rem; color:#888;'>Costo anual total</div>
                    </div>
                """, unsafe_allow_html=True)

                c_fin2.markdown(f"""
                    <div class='metric-card'>
                        <div style='font-size:0.9rem; color:#555;'>TIR (Mensual)</div>
                        <div class='big-metric'>{tir_mensual*100:.3f}%</div>
                        <div style='font-size:0.8rem; color:#888;'>Costo efectivo mes</div>
                    </div>
                """, unsafe_allow_html=True)

                c_fin3.markdown(f"""
                    <div class='metric-card'>
                        <div style='font-size:0.9rem; color:#555;'>VAN</div>
                        <div class='big-metric'>S/ {van_pagos:,.0f}</div>
                        <div style='font-size:0.8rem; color:#888;'>Valor Actual Neto</div>
                    </div>
                """, unsafe_allow_html=True)
                
                c_fin4.markdown(f"""
                    <div class='metric-card'>
                        <div style='font-size:0.9rem; color:#555;'>Total a Pagar</div>
                        <div class='big-metric'>S/ {total_pagado:,.0f}</div>
                        <div style='font-size:0.8rem; color:#888;'>Total acumulado</div>
                    </div>
                """, unsafe_allow_html=True)

                st.divider()
                st.subheader("📋 Cronograma Detallado")
                st.dataframe(df, use_container_width=True, height=400)
                
                excel = df_to_excel_bytes(df)
                st.download_button("📥 Descargar Excel", excel, f"Simulacion_{st.session_state.banco_selected}.xlsx")

            except Exception as e:
                st.error(f"Error: {e}")

if st.session_state["current_page"] == "Inicio": page_inicio()
elif st.session_state["current_page"] == "Simulador": page_simulador()
elif st.session_state["current_page"] == "Perfil": page_perfil()
elif st.session_state["current_page"] == "Clientes": page_clientes()
else: page_inicio()

st.divider()
st.markdown("<div style='text-align: center; color: gray;'>CreditHouse v4.0 - 2025</div>", unsafe_allow_html=True)