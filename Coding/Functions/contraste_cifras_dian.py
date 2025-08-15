# CARGA TOTALES DE CONTROL PARA VALIDACION -------------------------------------------------------------------------

import os
import zipfile
import pandas as pd

def carga_totales_control_dian(ruta_zip, fechas_validacion):
    """
    Extrae un archivo .xlsx de un .zip, lee las hojas relevantes que contienen
    los años presentes en fechas_validacion, limpia los datos y une los resultados.

    Parámetros:
    - ruta_zip: ruta del archivo .zip
    - fechas_validacion: lista de fechas con formato AAAAMM (int o str)

    Retorna:
    - DataFrame consolidado con columnas: FECHA, FOB_USD, PESO_NETO_KGM, REGISTROS
    """
    try:
        # Extraer años únicos desde fechas_validacion
        años_validos = {str(fecha)[:4] for fecha in fechas_validacion}

        # Obtener el nombre del archivo Excel dentro del ZIP
        with zipfile.ZipFile(ruta_zip, 'r') as z:
            nombre_xlsx = next((f for f in z.namelist() if f.endswith('.xlsx')), None)
            if not nombre_xlsx:
                raise FileNotFoundError("No se encontró ningún archivo .xlsx dentro del ZIP.")

            # Leer el contenido del archivo Excel directamente desde el ZIP
            with z.open(nombre_xlsx) as archivo_excel:
                xls = pd.ExcelFile(archivo_excel)
                hojas_objetivo = [hoja for hoja in xls.sheet_names if any(anio in hoja for anio in años_validos)]

                if not hojas_objetivo:
                    raise ValueError(f"No se encontraron hojas correspondientes a los años: {años_validos}")

                df_total = pd.DataFrame()

                for hoja in hojas_objetivo:
                    df_temp = pd.read_excel(xls, sheet_name=hoja, skiprows=4, usecols="A:D", nrows=12)
                    df_temp.columns = ["FECHA", "FOB_USD", "PESO_NETO_KGM", "REGISTROS"]
                    df_total = pd.concat([df_total, df_temp], ignore_index=True)

        # Limpieza final
        df_total.dropna(subset=["FECHA"], inplace=True)
        df_total = df_total[df_total["FECHA"].astype(str).str.match(r"^\d{6}$")]
        df_total["FECHA"] = df_total["FECHA"].astype(int)

        print("📄 Archivo de exportaciones cargado y consolidado correctamente.")
        return df_total

    except Exception as e:
        print(f"❌ Error al cargar archivo de exportaciones: {e}")
        return pd.DataFrame()


# FORMULA DE CONTRASTE DE CIFRAS DIAN VS SNOWFLAKE --------------------------------------------------------------------

import pandas as pd
import numpy as np

def contrastar_cifras_exportaciones(df_sf, df_dian, fechas_validacion):
    """
    Filtra y compara dos DataFrames (Snowflake vs DIAN) para un conjunto de fechas.

    Imprime un informe detallado mes a mes con las diferencias encontradas en las
    columnas FOB_USD, PESO_NETO_KGM y REGISTROS.

    Parámetros:
    - df_sf: DataFrame con los datos de Snowflake.
    - df_dian: DataFrame con los datos de control de la DIAN.
    - fechas_validacion: Lista de fechas (YYYYMM) a contrastar.
    """
    print("🚀 Iniciando contraste de cifras...")
    print(f"Fechas a validar: {sorted(fechas_validacion)}")
    print("-" * 50)

    # 1. Filtrar ambos DataFrames para que solo contengan las fechas de validación
    # y asegurarse de que estén ordenados por fecha para una comparación correcta.
    df_sf_filtrado = df_sf[df_sf['FECHA'].isin(fechas_validacion)].sort_values('FECHA').reset_index(drop=True)
    df_dian_filtrado = df_dian[df_dian['FECHA'].isin(fechas_validacion)].sort_values('FECHA').reset_index(drop=True)

    print(f"Registros encontrados en Snowflake para las fechas: {len(df_sf_filtrado)}")
    print(f"Registros encontrados en DIAN para las fechas:    {len(df_dian_filtrado)}")
    
    if len(df_sf_filtrado) != len(df_dian_filtrado):
        print("\n❌ ¡Error! El número de registros no coincide después de filtrar. No se puede continuar el contraste.")
        return

    if df_sf_filtrado.empty:
        print("\n❌ No hay datos para contrastar en las fechas especificadas.")
        return
        
    print("\n✅ Los DataFrames tienen el mismo tamaño. Iniciando comparación de valores...")
    print("-" * 50)

    # 2. Iterar sobre los DataFrames filtrados y comparar valores
    # Definimos una pequeña tolerancia para las comparaciones de números flotantes
    TOLERANCIA = 0.01  

    # Se usará para saber si hubo alguna diferencia en todo el proceso
    hubo_diferencias = False

    for i in range(len(df_sf_filtrado)):
        # Obtener las filas correspondientes de cada DataFrame
        fila_sf = df_sf_filtrado.iloc[i]
        fila_dian = df_dian_filtrado.iloc[i]
        fecha = fila_sf['FECHA']

        print(f"🔎 ---- MES: {fecha} ----")

        # Columnas a comparar
        columnas = ['FOB_USD', 'PESO_NETO_KGM', 'REGISTROS']

        for col in columnas:
            valor_sf = fila_sf[col]
            valor_dian = fila_dian[col]

            # Manejar el caso de que los valores sean NaN (nulos)
            if pd.isna(valor_sf) and pd.isna(valor_dian):
                print(f"  - {col}: Ambos valores son nulos. ✅ OK")
                continue
            elif pd.isna(valor_sf) or pd.isna(valor_dian):
                print(f"  - {col}: ⚠️ Diferencia (uno de los valores es nulo) -> SF: {valor_sf}, DIAN: {valor_dian}")
                hubo_diferencias = True
                continue

            # Calcular diferencia
            diferencia = valor_sf - valor_dian

            # Comparar usando la tolerancia para evitar problemas con decimales
            if abs(diferencia) <= TOLERANCIA:
                print(f"  - {col}: ✅ OK (Diferencia: {diferencia:,.2f})")
            else:
                print(f"  - {col}: ⚠️ Diferencia: {diferencia:,.2f} (SF: {valor_sf:,.2f}, DIAN: {valor_dian:,.2f})")
                hubo_diferencias = True
    
    print("-" * 50)
    if hubo_diferencias:
        print("🔴 Se encontraron diferencias durante el contraste.")
    else:
        print("🟢 ¡Éxito! Todas las cifras coinciden perfectamente.")
    print("✅ Contraste finalizado.")