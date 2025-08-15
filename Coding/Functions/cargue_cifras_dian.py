# FUNCIONES ASOCIADAS A CARGUE DE CIFRAS EXPORTACIONES ----------------------------------------------------------------

# CARGUE DE TABLAS A SNOWFLAKE DIAN -----------------------------------------------------------------------------------

import pandas as pd
import numpy as np
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
import time
import re
from datetime import datetime

def sf_append_dataframe_to_snowflake(
    df,
    table_name,
    sf_config,
    chunk_size=100000,
    force_column_alignment=True,
    add_metadata=True,
    verbose=True
):
    """
    Carga un DataFrame de Pandas a Snowflake como append a una tabla existente.
    Ajusta automáticamente tipos de datos y maneja errores comunes.

    Parámetros:
    - df (pd.DataFrame): DataFrame a cargar a Snowflake
    - table_name (str): Nombre completo de la tabla (schema.table o database.schema.table)
    - sf_config (dict): Configuración de conexión a Snowflake con user, password, account, etc.
    - chunk_size (int): Tamaño del chunk para la carga por lotes
    - force_column_alignment (bool): Si se deben alinear las columnas con las de la tabla destino
    - add_metadata (bool): Si se debe añadir columnas de metadatos (fecha de carga)
    - verbose (bool): Si se deben mostrar mensajes detallados del proceso

    Retorna:
    - tuple: (filas_cargadas, tiempo_segundos)
    """
    try:
        # Inicializar tiempo y variables
        tiempo_inicio = time.time()
        total_rows_loaded = 0

        if verbose:
            print(f"🔄 Iniciando carga de DataFrame a {table_name}")
            print(f"📊 Tamaño del DataFrame: {df.shape[0]} filas x {df.shape[1]} columnas")

        # Validar configuración
        required_keys = ['user', 'password', 'account']
        for key in required_keys:
            if key not in sf_config:
                raise ValueError(f"❌ Falta parámetro de configuración: {key}")

        # Conectar a Snowflake
        if verbose:
            print("🔌 Conectando a Snowflake...")
        conn = snowflake.connector.connect(**sf_config)
        cursor = conn.cursor()

        # Extraer partes del nombre de la tabla para evitar problemas con comillas
        db_name = None
        schema_name = None
        table_only = table_name

        # Dividir el nombre completo en sus partes
        if '.' in table_name:
            parts = table_name.split('.')
            if len(parts) == 3:  # database.schema.table
                db_name, schema_name, table_only = parts
            elif len(parts) == 2:  # schema.table
                schema_name, table_only = parts

        # Obtener estructura de la tabla destino
        try:
            if db_name and schema_name:
                query = f"SELECT COLUMN_NAME, DATA_TYPE FROM {db_name}.INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_only.upper()}' AND TABLE_SCHEMA = '{schema_name.upper()}'"
            elif schema_name:
                query = f"SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_only.upper()}' AND TABLE_SCHEMA = '{schema_name.upper()}'"
            else:
                query = f"SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_only.upper()}'"

            cursor.execute(query)
            columns_info = cursor.fetchall()

            if not columns_info:
                raise ValueError(f"❌ No se encontraron columnas para la tabla {table_name}")

            master_columns = [row[0] for row in columns_info]
            column_types = {row[0]: row[1] for row in columns_info}

            if verbose:
                print(f"✅ Tabla destino tiene {len(master_columns)} columnas")
        except Exception as e:
            raise Exception(f"❌ Error al obtener estructura de la tabla: {str(e)}")

        # Preparar DataFrame
        if verbose:
            print("🔄 Preparando DataFrame para carga...")

        # Normalizar nombres de columnas
        df.columns = [col.upper() for col in df.columns]

        # Columnas que deben ser tratadas como texto siempre
        columnas_forzar_texto = [
            'NIT_EXPORTADOR_', 'COD_LUGAR_SALIDA_NUM', 'COD_UNIDAD_FISICA',
            'COD_ADUANA_DESPACHO', 'COD_ADUANA_SALIDA', 'COD_REGION_ORIGEN',
            'COD_REGION_PROCEDENCIA', 'COD_PAIS_DESTINO_NUM', 'COD_PAIS_DESTINO_ALF',
            'COD_NACIONALIDAD_BANDERA', 'COD_UNIDAD_FISICA_ALF', 'COD_MONEDA_TRANSACCION',
            'COD_EXPORTACION_TRANSITO', 'COD_MODALIDAD_PRECEDENTE'
        ]

        # Columnas numéricas
        columnas_numericas = [
            'VALOR_FOB_USD', 'PESO_BRUTO_KGS', 'PESO_NETO_KGS', 'CANTIDAD_UNIDADES_FISICAS',
            'VALOR_FOB_PESOS', 'VLR_SERIE_AGREGADO_NAL_USD', 'VALOR_SERIE_FLETES_USD',
            'VALOR_SERIE_SEGUROS_USD', 'VLR_SERIE_OTROS_GASTOS_USD'
        ]

        # Columnas IDs numéricas
        columnas_ids_numericos = [
            'NIT_EXPORTADOR', 'NIT_DECLARANTE', 'NUMERO_FORMULARIO', 'NUMERO_SERIE',
            'NUM_ARTICULO', 'SUBPARTIDA'
        ]

        # Columnas fechas
        columnas_fechas = [
            'FECHA_PROCESO', 'FECHA_SOLICITUD_AUTO_EMBARQUE', 'FECHA_DECLARACION_EXPORTACION',
            'FECH_DECLA_EXPORTACION_ANT', 'FECH_DECLA_PRECEDENTE'
        ]

        # Añadir metadatos si se requiere
        if add_metadata:
            if 'FECHA_CARGA' in master_columns and 'FECHA_CARGA' not in df.columns:
                df['FECHA_CARGA'] = pd.Timestamp.now()

        # Alinear columnas si es necesario
        if force_column_alignment:
            # Crear un DataFrame vacío con las columnas de la tabla destino
            aligned_df = pd.DataFrame(columns=master_columns)

            # Copiar los datos del DataFrame original a las columnas correspondientes
            for col in master_columns:
                if col in df.columns:
                    aligned_df[col] = df[col]
                else:
                    # Columna no presente en el DataFrame, llenar con None
                    aligned_df[col] = None

            df = aligned_df

            if verbose:
                print(f"📝 DataFrame alineado con columnas de la tabla destino")

        # Preprocesamiento de datos
        for columna in df.columns:
            # Saltar columnas que no están en el DataFrame
            if columna not in df.columns:
                continue

            # Primero convertir todas las columnas problemáticas a texto
            if columna in columnas_forzar_texto:
                df[columna] = df[columna].astype(str)
                df[columna] = df[columna].replace(['nan', 'None', 'NaN', '<NA>'], None)
                # Limpiar espacios iniciales y finales
                non_null_mask = df[columna].notnull()
                if non_null_mask.any():
                    df.loc[non_null_mask, columna] = df.loc[non_null_mask, columna].str.strip()

            # Columnas reconocidas como numéricas
            elif columna in columnas_numericas:
                try:
                    df[columna] = pd.to_numeric(df[columna], errors='coerce')
                    df[columna] = df[columna].replace({np.nan: None})
                except Exception as e:
                    if verbose:
                        print(f"⚠️ Error al convertir columna numérica {columna}: {str(e)}")

            # Columnas de ID que deben ser numéricas
            elif columna in columnas_ids_numericos:
                try:
                    df[columna] = pd.to_numeric(df[columna], errors='coerce')
                    df[columna] = df[columna].replace({np.nan: None})
                except Exception as e:
                    if verbose:
                        print(f"⚠️ Error al convertir columna ID {columna}: {str(e)}")

            # Columnas de fechas
            elif columna in columnas_fechas:
                try:
                    df[columna] = pd.to_numeric(df[columna], errors='coerce')
                    df[columna] = df[columna].replace({np.nan: None})
                except Exception as e:
                    if verbose:
                        print(f"⚠️ Error al convertir columna fecha {columna}: {str(e)}")

            # Para columnas de texto/string (detectadas por tipo)
            elif df[columna].dtype == object:
                # Convertir 'nan' a None y mantener como string
                df[columna] = df[columna].replace('nan', None)
                df[columna] = df[columna].replace({np.nan: None})

            # Para otras columnas, solo reemplazar NaN con None
            else:
                df[columna] = df[columna].replace({np.nan: None})

        # Cargar DataFrame a Snowflake en chunks si es grande
        if verbose:
            print(f"☁️ Cargando DataFrame a Snowflake...")

        # Si el DataFrame es muy grande, dividirlo en chunks
        if len(df) > chunk_size:
            chunks = [df[i:i+chunk_size] for i in range(0, len(df), chunk_size)]

            if verbose:
                print(f"📊 Dividiendo DataFrame en {len(chunks)} chunks de ~{chunk_size} filas cada uno")

            for i, chunk_df in enumerate(chunks):
                chunk_start_time = time.time()

                try:
                    # Usar los parámetros separados para database, schema y table
                    success, nchunks, nrows, _ = write_pandas(
                        conn,
                        chunk_df,
                        table_only,  # Solo el nombre de la tabla
                        database=db_name,  # Parámetro separado para la base de datos
                        schema=schema_name,  # Parámetro separado para el esquema
                        chunk_size=chunk_size,
                        overwrite=False,
                        auto_create_table=False,
                        quote_identifiers=False  # Evitar comillas adicionales
                    )

                    chunk_elapsed_time = time.time() - chunk_start_time
                    total_rows_loaded += nrows

                    if verbose:
                        print(f"✅ Chunk {i+1}/{len(chunks)} cargado: {nrows:,} filas en {chunk_elapsed_time:.2f} segundos")

                except Exception as e:
                    if verbose:
                        print(f"❌ Error al cargar chunk {i+1}: {str(e)}")
                    # Intentar con un tamaño de chunk más pequeño como fallback
                    try:
                        if verbose:
                            print(f"🔄 Intentando cargar con chunk más pequeño...")
                        # Dividir el chunk en partes más pequeñas
                        subchunk_size = len(chunk_df) // 5
                        for j in range(0, len(chunk_df), subchunk_size):
                            sub_df = chunk_df.iloc[j:j+subchunk_size]
                            success, sub_nchunks, sub_nrows, _ = write_pandas(
                                conn,
                                sub_df,
                                table_only,
                                database=db_name,
                                schema=schema_name,
                                chunk_size=subchunk_size,
                                overwrite=False,
                                auto_create_table=False,
                                quote_identifiers=False
                            )

                            total_rows_loaded += sub_nrows

                            if verbose:
                                print(f"  ✅ Sub-chunk {j//subchunk_size + 1} cargado: {sub_nrows:,} filas")

                    except Exception as sub_e:
                        if verbose:
                            print(f"❌ Error al cargar con chunk más pequeño: {str(sub_e)}")
        else:
            # Si es pequeño, cargar directamente
            try:
                success, nchunks, nrows, _ = write_pandas(
                    conn,
                    df,
                    table_only,
                    database=db_name,
                    schema=schema_name,
                    chunk_size=chunk_size,
                    overwrite=False,
                    auto_create_table=False,
                    quote_identifiers=False
                )

                total_rows_loaded += nrows

                if verbose:
                    print(f"✅ DataFrame cargado exitosamente: {nrows:,} filas")

            except Exception as e:
                if verbose:
                    print(f"❌ Error al cargar DataFrame: {str(e)}")
                return 0, time.time() - tiempo_inicio

        # Cierre y resumen
        elapsed_time = time.time() - tiempo_inicio

        if verbose:
            print("\n" + "="*50)
            print("🏁 RESUMEN DE LA CARGA")
            print("="*50)
            print(f"📊 Total filas cargadas: {total_rows_loaded:,}")
            print(f"⏱️ Tiempo total: {elapsed_time:.2f} segundos")
            if total_rows_loaded > 0:
                print(f"⚡ Velocidad promedio: {total_rows_loaded/elapsed_time:.2f} filas/segundo")
            print("="*50)

        return total_rows_loaded, elapsed_time

    except Exception as e:
        print(f"❌ ERROR GENERAL: {str(e)}")
        import traceback
        print(f"📋 Detalle del error:\n{traceback.format_exc()}")
        return 0, time.time() - tiempo_inicio if 'tiempo_inicio' in locals() else 0

    finally:
        if 'conn' in locals() and conn:
            conn.close()
            if verbose:
                print("🔌 Conexión a Snowflake cerrada")

# PROCESAR Y CARGAR ARCHIVOS DE EXPORTACIONES (PRELIMINAR) -------------------------------------------------------------------------

import pandas as pd
import os
import time
import json
from datetime import datetime
from Functions.general_utils import procesar_zip_optimizado

def procesar_y_cargar_archivos_exportaciones_con_checkpoint(lista_archivos, ruta_raw_data, sf_config,
                                                           checkpoint_path='checkpoint_exportaciones.json'):
    """
    Procesa una lista de archivos ZIP con datos de exportaciones y los carga a Snowflake,
    con soporte para checkpoint y reanudación del proceso.

    Args:
        lista_archivos: Lista de nombres de archivos ZIP a procesar
        ruta_raw_data: Ruta base donde se encuentran los archivos ZIP
        sf_config: Configuración de conexión a Snowflake
        checkpoint_path: Ruta al archivo de checkpoint

    Returns:
        dict: Estadísticas del proceso completo
    """
    # Verificar si existe un checkpoint previo
    checkpoint = {}
    archivos_procesados = []

    if os.path.exists(checkpoint_path):
        try:
            with open(checkpoint_path, 'r') as f:
                checkpoint = json.load(f)
                archivos_procesados = checkpoint.get('archivos_procesados', [])

            print(f"Checkpoint encontrado. Se han procesado previamente {len(archivos_procesados)} archivos.")
            print(f"Archivos ya procesados: {', '.join(archivos_procesados)}")
        except Exception as e:
            print(f"Error al cargar checkpoint: {str(e)}. Iniciando proceso desde cero.")
            checkpoint = {
                'archivos_procesados': [],
                'total_filas_cargadas': 0,
                'tiempo_acumulado': 0,
                'resultados_detallados': []
            }
    else:
        print("No se encontró checkpoint previo. Iniciando proceso desde cero.")
        checkpoint = {
            'archivos_procesados': [],
            'total_filas_cargadas': 0,
            'tiempo_acumulado': 0,
            'resultados_detallados': []
        }

    # Variables para estadísticas globales
    tiempo_inicio_global = time.time()
    total_filas_cargadas = checkpoint.get('total_filas_cargadas', 0)
    tiempo_acumulado = checkpoint.get('tiempo_acumulado', 0)
    resultados_por_archivo = checkpoint.get('resultados_detallados', [])

    # Filtrar archivos ya procesados
    archivos_pendientes = [a for a in lista_archivos if a not in archivos_procesados]

    print(f"Iniciando procesamiento de {len(archivos_pendientes)} archivos pendientes de un total de {len(lista_archivos)}.")
    print("=" * 80)

    # Iterar sobre cada archivo pendiente
    for idx, nombre_zip in enumerate(archivos_pendientes, 1):
        tiempo_inicio_archivo = time.time()
        print(f"\n[{idx}/{len(archivos_pendientes)}] Procesando: {nombre_zip}")

        # Ruta completa al archivo ZIP
        ruta_zip_completa = os.path.join(ruta_raw_data, nombre_zip)

        # Verificar si el archivo existe
        if not os.path.exists(ruta_zip_completa):
            print(f"ERROR: No se encontró el archivo {ruta_zip_completa}")
            resultados_por_archivo.append({
                'archivo': nombre_zip,
                'estado': 'ERROR',
                'mensaje': 'Archivo no encontrado',
                'filas_cargadas': 0,
                'tiempo_proceso': 0
            })

            # Actualizar checkpoint
            _actualizar_checkpoint(checkpoint_path, archivos_procesados,
                                total_filas_cargadas, tiempo_acumulado, resultados_por_archivo)
            continue

        try:
            # 1. Cargar el archivo a un DataFrame
            print(f"Cargando datos del archivo {nombre_zip}...")
            df = procesar_zip_optimizado(
                ruta_zip_completa,
                skiprows=0,
                nrows=10_000_000,  # Ajustar según necesidad
                chunksize=50000,
                encoding='latin1'
            )

            if df is None:
                print(f"ERROR: No se pudo cargar el archivo {nombre_zip}")
                resultados_por_archivo.append({
                    'archivo': nombre_zip,
                    'estado': 'ERROR',
                    'mensaje': 'Error al cargar el archivo',
                    'filas_cargadas': 0,
                    'tiempo_proceso': time.time() - tiempo_inicio_archivo
                })

                # Actualizar checkpoint
                _actualizar_checkpoint(checkpoint_path, archivos_procesados,
                                    total_filas_cargadas, tiempo_acumulado, resultados_por_archivo)
                continue

            # Extraer nombre del archivo y año para metadatos
            nombre_archivo_base = nombre_zip  # Ya tenemos el nombre base
            ano_archivo_valor = "Desconocido"
            if '_' in nombre_archivo_base:
                partes = nombre_archivo_base.split('_')
                for parte in partes:
                    if parte.isdigit() and len(parte) == 4:
                        ano_archivo_valor = parte
                        break

            print(f"📄 Nombre de archivo extraído: {nombre_archivo_base}")
            print(f"📅 Año de archivo extraído: {ano_archivo_valor}")

            # Registrar metadatos del origen
            if isinstance(df, pd.DataFrame):
                # Agregar columnas de metadatos
                df['archivo'] = nombre_archivo_base
                df['ano_archivo'] = ano_archivo_valor

                print(f"Archivo cargado con éxito. Dimensiones: {df.shape}")
            else:
                print("Archivo listo para procesamiento por chunks (iterador devuelto)")

            # 2. Cargar a Snowflake
            print(f"Cargando datos a Snowflake...")
            filas_cargadas, tiempo_proceso = sf_append_dataframe_to_snowflake(
                df=df,
                table_name='BD_EXPORTACIONES_DIAN.EXPORTACIONES.TABLE_EXPORTACIONES_DIAN',
                sf_config=sf_config,
                chunk_size=100_000,
                force_column_alignment=True,
                add_metadata=True,
                verbose=True
            )

            # Actualizar contadores globales
            total_filas_cargadas += filas_cargadas
            tiempo_proceso_real = time.time() - tiempo_inicio_archivo

            # Registrar resultado
            resultados_por_archivo.append({
                'archivo': nombre_zip,
                'estado': 'ÉXITO',
                'mensaje': f'Procesado correctamente',
                'filas_cargadas': filas_cargadas,
                'tiempo_proceso': tiempo_proceso_real
            })

            # Actualizar lista de archivos procesados
            archivos_procesados.append(nombre_zip)

            # Actualizar tiempo acumulado
            tiempo_acumulado += tiempo_proceso_real

            print(f"Archivo {nombre_zip} procesado y cargado con éxito.")
            print(f"Filas cargadas: {filas_cargadas:,}")
            print(f"Tiempo proceso: {tiempo_proceso_real:.2f} segundos ({tiempo_proceso_real/60:.2f} minutos)")

            # Actualizar checkpoint después de cada archivo exitoso
            _actualizar_checkpoint(checkpoint_path, archivos_procesados,
                                 total_filas_cargadas, tiempo_acumulado, resultados_por_archivo)

        except Exception as e:
            print(f"ERROR en el procesamiento de {nombre_zip}: {str(e)}")
            resultados_por_archivo.append({
                'archivo': nombre_zip,
                'estado': 'ERROR',
                'mensaje': str(e),
                'filas_cargadas': 0,
                'tiempo_proceso': time.time() - tiempo_inicio_archivo
            })

            # Actualizar checkpoint incluso en caso de error
            _actualizar_checkpoint(checkpoint_path, archivos_procesados,
                                 total_filas_cargadas, tiempo_acumulado, resultados_por_archivo)

    # Calcular tiempo total de la ejecución actual
    tiempo_ejecucion_actual = time.time() - tiempo_inicio_global
    tiempo_total = tiempo_acumulado + tiempo_ejecucion_actual

    # Reporte final
    print("\n" + "="*80)
    print("RESUMEN DEL PROCESO COMPLETO")
    print("="*80)
    print(f"Total archivos en la lista: {len(lista_archivos)}")
    print(f"Total archivos procesados: {len(archivos_procesados)}")
    print(f"Total archivos con éxito: {sum(1 for r in resultados_por_archivo if r['estado'] == 'ÉXITO')}")
    print(f"Total archivos con error: {sum(1 for r in resultados_por_archivo if r['estado'] == 'ERROR')}")
    print(f"Total de filas cargadas: {total_filas_cargadas:,}")
    print(f"Tiempo total de ejecución (todas las sesiones): {tiempo_total:.2f} segundos ({tiempo_total/60:.2f} minutos)")
    print("="*80)

    # Detalles por archivo
    print("\nDETALLES POR ARCHIVO:")
    for resultado in resultados_por_archivo:
        print(f"- {resultado['archivo']}: {resultado['estado']} - {resultado['filas_cargadas']:,} filas - " +
              f"{resultado['tiempo_proceso']:.2f} segundos")

    # Si todos los archivos se procesaron con éxito, eliminar el checkpoint
    if len(archivos_procesados) == len(lista_archivos):
        print("\nTodos los archivos han sido procesados. Eliminando archivo de checkpoint.")
        try:
            os.remove(checkpoint_path)
        except Exception as e:
            print(f"Error al eliminar checkpoint: {str(e)}")

    return {
        'total_archivos': len(lista_archivos),
        'archivos_procesados': len(archivos_procesados),
        'archivos_exitosos': sum(1 for r in resultados_por_archivo if r['estado'] == 'ÉXITO'),
        'archivos_error': sum(1 for r in resultados_por_archivo if r['estado'] == 'ERROR'),
        'total_filas_cargadas': total_filas_cargadas,
        'tiempo_total': tiempo_total,
        'resultados_detallados': resultados_por_archivo
    }

def _actualizar_checkpoint(checkpoint_path, archivos_procesados, total_filas_cargadas,
                         tiempo_acumulado, resultados_detallados):
    """Función auxiliar para actualizar el archivo de checkpoint"""
    checkpoint = {
        'archivos_procesados': archivos_procesados,
        'total_filas_cargadas': total_filas_cargadas,
        'tiempo_acumulado': tiempo_acumulado,
        'resultados_detallados': resultados_detallados,
        'ultima_actualizacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    # Guardar checkpoint
    try:
        with open(checkpoint_path, 'w') as f:
            json.dump(checkpoint, f, indent=4)
        print(f"Checkpoint actualizado: {checkpoint_path}")
    except Exception as e:
        print(f"ERROR al guardar checkpoint: {str(e)}")

