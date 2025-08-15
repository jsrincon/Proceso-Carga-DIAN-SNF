# FUNCIONES GENERALES:

# EXTRAER NOMBRES DE ZIP AUTOMATICAMENTE ------------------------------------------------------------------------------

import os
import re

def obtener_nombres_archivos_zip(ruta_data):
    """
    Identifica los archivos de exportaciones en la ruta especificada y devuelve el más reciente
    junto con los demás para reprocesar, si existen.

    Args:
        ruta_data (str): Ruta donde se encuentran los archivos ZIP.

    Returns:
        tuple: (nombre_zip_ultimo_mes, lista_archivos_zip_reprocesar o None)
    """
    print("🔍 Buscando archivos ZIP en la ruta especificada...")

    # Regex para extraer mes y año del nombre
    patron = r"^(\d{2})_Exportaciones_(\d{4})_.*\.zip$"
    archivos_validos = []

    try:
        for archivo in os.listdir(ruta_data):
            if archivo.endswith(".zip"):
                coincidencia = re.match(patron, archivo)
                if coincidencia:
                    mes = int(coincidencia.group(1))
                    anio = int(coincidencia.group(2))
                    archivos_validos.append(((anio, mes), archivo))

        if not archivos_validos:
            print("❌ No se encontraron archivos con el formato esperado: MM_Exportaciones_AAAA_MesTexto.zip")
            raise ValueError("Archivos no encontrados o mal nombrados.")

        # Ordenar por año y mes (de mayor a menor)
        archivos_ordenados = sorted(archivos_validos, reverse=True)

        # Asignar el más reciente
        nombre_zip_ultimo_mes = archivos_ordenados[0][1]

        # Archivos restantes
        restantes = [archivo for _, archivo in archivos_ordenados[1:]]

        print(f"✅ Archivo más reciente detectado: {nombre_zip_ultimo_mes}")

        if restantes:
            print(f"📦 Archivos para reprocesar encontrados: {restantes}")
            return nombre_zip_ultimo_mes, restantes
        else:
            print("ℹ️ No se detectaron archivos adicionales para reprocesar.")
            return nombre_zip_ultimo_mes, None

    except Exception as e:
        print(f"🚨 Error durante la lectura de archivos: {str(e)}")
        raise

# SOLICITAR NOMBRE DE UN ARCHIVO ZIP ----------------------------------------------------------------------------------

def solicitar_archivo_zip():
    """
    Solicita al usuario el nombre de un archivo ZIP,
    asegura que tenga la extensión correcta,
    y lo devuelve como string.

    Returns:
        str: nombre del archivo con extensión .zip
    """
    nombre = input("📦 Ingresa el nombre del archivo ZIP (sin extensión o con ella): ").strip()

    if not nombre.lower().endswith(".zip"):
        nombre += ".zip"

    print(f"✅ Archivo asignado a nombre_zip_ultimo_mes: {nombre}")
    
    return nombre

# SOLICITAR NOMBRE DE VARIOS ARCHIVOS ZIP -----------------------------------------------------------------------------

def solicitar_archivos_zip():
    """
    Solicita uno o varios nombres de archivos ZIP al usuario.
    Asegura que cada uno tenga la extensión '.zip' y los acumula en una lista.

    Returns:
        list: Lista de nombres de archivos .zip ingresados
    """
    archivos_zip = []

    while True:
        nombre = input("📦 Ingresa el nombre del archivo ZIP (sin extensión o con ella): ").strip()

        if not nombre.lower().endswith(".zip"):
            nombre += ".zip"

        archivos_zip.append(nombre)

        # Confirmar si desea agregar más
        continuar = input("➕ ¿Deseas agregar otro archivo ZIP? (sí/no): ").strip().lower()
        if continuar not in ["sí", "si", "s"]:
            break

    # Mostrar resumen final
    print("\n✅ Lista de archivos ZIP ingresados:")
    for i, archivo in enumerate(archivos_zip, start=1):
        print(f"{i}. {archivo}")

    return archivos_zip

# SOLICITAR AÑO PROCESAMIENTO -----------------------------------------------------------------------------------------

def solicitar_año_procesamiento():
    """
    Solicita al usuario el año del archivo a procesar,
    lo asigna a variables numérica y de texto,
    y devuelve ambas.

    Returns:
        tuple: (año_numero (int), año_texto (str))
    """
    while True:
        año_usuario = input("📅 Ingresa el año del archivo a procesar: ").strip()

        if año_usuario.isdigit() and len(año_usuario) == 4:
            año_numero = int(año_usuario)
            año_texto = str(año_numero)
            print(f"✅ Año asignado a año_numero: {año_numero}")
            return año_numero, año_texto
        else:
            print("⚠️ Por favor, ingresa un año válido de 4 dígitos (por ejemplo: 2025).")
            
# EXTRACCION FECHAS DE REPROCESAMIENTO (FROM ZIP DIAN) ----------------------------------------------------------------
            
def extraer_fechas_proceso_desde_archivos(lista_archivos):
    """
    Extrae los valores de FECHA_PROCESO a partir de nombres de archivos .zip con el formato:
    'MM_Exportaciones_AAAA_MesNombre.zip'

    Args:
        lista_archivos (list): Lista de nombres de archivos .zip

    Returns:
        list: Lista de enteros con formato AAMM (ej: 202503)
    """
    
    import re
    
    fechas = []

    for nombre in lista_archivos:
        match = re.match(r"(\d{2})_.*_(\d{4})", nombre)
        if match:
            mes, año = match.groups()
            fecha_proceso = int(f"{año}{mes}")
            fechas.append(fecha_proceso)
        else:
            print(f"⚠️ No se pudo extraer fecha de: {nombre}")

    if fechas:
        print("\n✅ Fechas de proceso extraídas:")
        for f in fechas:
            print(f"- {f}")
    else:
        print("⚠️ No se extrajo ninguna fecha válida.")

    return fechas

# CONFIGURACION VISUAL DE PANDAS --------------------------------------------------------------------------------------------------

def configuracion_visual_pandas_dian():
    """
    Aplica configuraciones estándar de visualización para pandas en el proyecto DIAN.
    """
    
    import pandas as pd
    import warnings
    
    # Ocultar warnings
    warnings.filterwarnings('ignore')

    # Mostrar todas las columnas
    pd.options.display.max_columns = None

    # Mostrar floats con dos decimales
    pd.options.display.float_format = '{:,.2f}'.format

    # Mostrar todo el contenido de una celda
    pd.set_option('display.max_colwidth', None)

# OBTENER HORA COLOMBIA -----------------------------------------------------------------------------------------------

def mostrar_hora_colombia():
    """
    Muestra en consola la fecha y hora actual en Colombia en formato YYYY-MM-DD HH:MM:SS.
    """
    
    import pytz
    from datetime import datetime
    
    zona_colombia = pytz.timezone('America/Bogota')
    fecha_hora_colombia = datetime.now(zona_colombia)
    print("Hora en Colombia:", fecha_hora_colombia.strftime("%Y-%m-%d %H:%M:%S"))

# MEDICION DE TIEMPO --------------------------------------------------------------------------------------------------

def medir_tiempo(nombre_seccion=""):
    """
    Crea un medidor de tiempo simple y elegante.

    Parámetros:
    nombre_seccion (str): Nombre identificativo de la sección a medir (opcional)

    Retorna:
    function: Función que al llamarla imprime el tiempo transcurrido
    """
    
    import time
    from datetime import timedelta
    
    tiempo_inicio = time.time()

    def imprimir_tiempo():
        tiempo_total = time.time() - tiempo_inicio
        # Convertimos a un formato más legible usando timedelta
        tiempo_formateado = str(timedelta(seconds=tiempo_total))

        # Si se proporcionó un nombre de sección, lo incluimos en el mensaje
        seccion = f" para {nombre_seccion}" if nombre_seccion else ""
        print(f"Tiempo transcurrido{seccion}: {tiempo_formateado}")

    return imprimir_tiempo

# PROCESAR ARCHIVO ZIP INDIVIDUALMENTE OPTIMIZADO ---------------------------------------------------------------------

import pandas as pd
import zipfile
import os
import time
import io
import gc
import numpy as np
import concurrent.futures
import re
import unicodedata
from typing import List, Dict, Optional, Tuple, Set, Any, Union

def procesar_zip_optimizado(
    ruta_zip: str,
    skiprows: int = 0,
    nrows: Optional[int] = None,
    chunksize: Optional[int] = None,
    use_cols: Optional[Union[List[str], Any]] = None,
    dtype: Optional[Dict[str, Any]] = None,
    encoding: Optional[str] = None
) -> Optional[Union[pd.DataFrame, pd.io.parsers.TextFileReader]]:
    """
    Procesa eficientemente un archivo ZIP que contiene archivos CSV, TXT o Excel.

    - Lee directamente desde la memoria para evitar E/S de disco.
    - Permite leer en chunks (para archivos grandes) y limitar el número de filas.
    - Detecta el separador adecuado en archivos TXT vs. CSV.

    Args:
        ruta_zip (str): Ruta completa al archivo ZIP.
        skiprows (int): Número de filas iniciales a omitir.
        nrows (int, optional): Número máximo de filas a leer.
        chunksize (int, optional): Tamaño de chunk para lectura en partes.
        use_cols (list o callable, optional): Columnas a leer.
        dtype (dict, optional): Diccionario de tipos para optimizar lectura.
        encoding (str, optional): Codificación a utilizar.

    Returns:
        pd.DataFrame, pd.io.parsers.TextFileReader o None:
          - DataFrame consolidado si se leen uno o varios archivos.
          - Iterador (TextFileReader) si se usa chunksize y se encontró un único CSV/TXT.
          - None en caso de errores o archivos no compatibles.
    """
    inicio = time.time()

    if not os.path.exists(ruta_zip):
        print(f"Error: El archivo ZIP '{ruta_zip}' no existe.")
        return None

    try:
        with zipfile.ZipFile(ruta_zip, 'r') as zip_ref:
            # Filtrar archivos compatibles (CSV, TXT, XLS, XLSX)
            file_list = [
                finfo.filename for finfo in zip_ref.infolist()
                if not finfo.is_dir() and
                   not os.path.basename(finfo.filename).startswith(('.', '__')) and
                   finfo.filename.lower().endswith(('.csv', '.xls', '.xlsx', '.txt'))
            ]

            if not file_list:
                print(f"Advertencia: No se encontraron archivos compatibles en '{ruta_zip}'.")
                return None

            # Caso especial: Si hay un solo archivo CSV/TXT y se usa chunksize
            is_single_csv = len(file_list) == 1 and file_list[0].lower().endswith(('.csv', '.txt'))
            if chunksize is not None and is_single_csv:
                unique_file = file_list[0]
                print(f"Procesando archivo único CSV/TXT '{unique_file}' en modo chunksize.")
                try:
                    with zip_ref.open(unique_file, 'r') as stream:
                        iterator = pd.read_csv(
                            stream,
                            skiprows=skiprows,
                            nrows=nrows,
                            chunksize=chunksize,
                            usecols=use_cols,
                            dtype=dtype,
                            encoding=encoding,
                            sep='|' if unique_file.lower().endswith('.txt') else ','
                        )
                        print(f"Iterador creado en {time.time() - inicio:.2f} segundos.")
                        return iterator
                except Exception as e:
                    print(f"Error leyendo '{unique_file}' en chunks: {e}")
                    return None

            # Caso general: múltiples archivos o sin chunksize
            dataframes = []
            print(f"Procesando {len(file_list)} archivo(s) en '{ruta_zip}'...")
            for filename in file_list:
                print(f"  Leyendo '{filename}'...", end='')
                try:
                    file_bytes = zip_ref.read(filename)
                    file_stream = io.BytesIO(file_bytes)

                    if filename.lower().endswith(('.csv', '.txt')):
                        func = pd.read_csv
                        params = {
                            'skiprows': skiprows,
                            'nrows': nrows,
                            'usecols': use_cols,
                            'dtype': dtype,
                            'encoding': encoding,
                            'sep': '|' if filename.lower().endswith('.txt') else ','
                        }
                        if chunksize is not None:
                            # Procesamiento por chunks
                            chunk_list = []
                            total_rows = 0
                            iter_csv = func(file_stream, chunksize=chunksize, **params)
                            for chunk in iter_csv:
                                if nrows is not None:
                                    rows_restantes = nrows - total_rows
                                    if rows_restantes <= 0:
                                        break
                                    if len(chunk) > rows_restantes:
                                        chunk = chunk.iloc[:rows_restantes]
                                total_rows += len(chunk)
                                chunk_list.append(chunk)
                            if chunk_list:
                                df = pd.concat(chunk_list, ignore_index=True)
                                print(f" -> {total_rows} filas leídas.")
                                dataframes.append(df)
                            else:
                                print(" -> Sin datos en chunks.")
                        else:
                            df = func(file_stream, **params)
                            print(f" -> {len(df)} filas leídas.")
                            dataframes.append(df)

                    elif filename.lower().endswith(('.xls', '.xlsx')):
                        df = pd.read_excel(
                            file_stream,
                            skiprows=skiprows,
                            nrows=nrows,
                            usecols=use_cols,
                            dtype=dtype,
                            engine=None
                        )
                        print(f" -> {len(df)} filas leídas (Excel).")
                        dataframes.append(df)
                except Exception as e:
                    print(f"\n    Error al procesar '{filename}': {e}")
                    print("    Se omite este archivo.")

            if not dataframes:
                print(f"\nAdvertencia: No se pudo cargar datos desde '{ruta_zip}'.")
                print(f"Tiempo total: {time.time() - inicio:.2f} segundos.")
                return None

            print(f"\nConcatenando {len(dataframes)} DataFrame(s)...")
            final_df = dataframes[0] if len(dataframes) == 1 else pd.concat(dataframes, ignore_index=True)
            print(f"Proceso completado en {time.time() - inicio:.2f} segundos. DataFrame final: {final_df.shape}")
            return final_df

    except zipfile.BadZipFile:
        print(f"Error: '{ruta_zip}' no es un ZIP válido o está corrupto.")
        return None
    except Exception as e:
        print(f"Error inesperado en '{ruta_zip}': {e}")
        return None