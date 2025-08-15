# FUNCIONES SNOWFLAKE:

import pandas as pd

# CARGAR CONFIGURACION Y LLAVES DE SNOWFLAKE -------------------------------------------------------------------------------------------------
def cargar_config_snowflake(ruta_archivo):
    """
    Carga las credenciales de Snowflake desde un archivo JSON.

    Args:
        ruta_archivo (str): Ruta absoluta o relativa del archivo JSON con las credenciales.

    Returns:
        dict: Diccionario con la configuración de conexión a Snowflake.
    """
    
    import os
    import json
    
    with open(ruta_archivo, 'r') as f:
        configuracion = json.load(f)
    
    print("🔐 Configuración de Snowflake cargada correctamente.")
    return configuracion

# CONSULTA DE DATOS: QUERY DE SNOWFLAKE A DATAFRAME EN PYTHON  --------------------------------------------------------

def st_query_to_snowflake_and_return_dataframe(query, sf_config, limit=None):
    """
    Ejecuta una consulta SQL en Snowflake y devuelve los resultados en un DataFrame de Pandas.

    Args:
        query (str): La consulta SQL a ejecutar en Snowflake.
        sf_config (dict): Un diccionario que contiene la configuración de conexión a Snowflake.
                          Debe incluir las siguientes claves:
                          - 'user': El nombre de usuario de Snowflake.
                          - 'password': La contraseña del usuario de Snowflake.
                          - 'account': El identificador de cuenta de Snowflake.
                          - 'warehouse': El nombre del almacén de datos en Snowflake (opcional).
                          - 'db': El nombre de la base de datos en Snowflake (opcional).
                          - 'schema': El nombre del esquema en Snowflake (opcional).
        limit (int, optional): El número máximo de filas a devolver. Si se proporciona, se agrega un límite
                               a la consulta SQL. Por defecto es None, lo que significa que no se aplica límite.

    Returns:
        pd.DataFrame: Un DataFrame de Pandas que contiene los resultados de la consulta SQL.

    Raises:
        snowflake.connector.errors.ProgrammingError: Si hay un error al ejecutar la consulta SQL en Snowflake.
    """
    import pandas as pd
    import snowflake.connector

    try:
        # Establecer la conexión a Snowflake utilizando la configuración proporcionada
        conn = snowflake.connector.connect(
            user=sf_config['user'],
            password=sf_config['password'],
            account=sf_config['account'],
            warehouse=sf_config.get('warehouse'),  # Opcional, aunque útil para llevar seguimiento.
            db=sf_config.get('db'),    # Opcional
            schema=sf_config.get('schema')         # Opcional
        )

        # Crear un cursor para ejecutar la consulta
        with conn.cursor() as cs:
            # Agregar límite a la consulta solo si se proporciona un valor para limit
            if limit is not None:
                query += f" LIMIT {limit}"

            # Ejecutar la consulta SQL
            cs.execute(query)

            # Obtener los nombres de las columnas
            column_names = [desc[0] for desc in cs.description]

            # Obtener los resultados de la consulta
            results = cs.fetchall()

            # Crear un DataFrame de Pandas con los resultados
            df = pd.DataFrame(results, columns=column_names)

        return df

    except snowflake.connector.errors.ProgrammingError as e:
        # Manejar errores específicos de Snowflake
        print(f"Error al ejecutar la consulta: {e}")
        print(f"Consulta que falló: {query}")
        return pd.DataFrame()  # Devolver DataFrame vacío en caso de error

    finally:
        # Cerrar la conexión a Snowflake
        if 'conn' in locals():
            conn.close()
            
# CREAR TABLA DE RESPALDO DESDE TABLA ORIGINAL  -----------------------------------------------------------------------
            
def crear_copia_seguridad_tabla_snowflake(sf_config, database, schema, tabla_original, tabla_backup):
    query = f"""
    CREATE OR REPLACE TABLE {database}.{schema}.{tabla_backup} AS
    SELECT * FROM {database}.{schema}.{tabla_original};
    """
    try:
        print(f"🛠 Creando copia de seguridad: {tabla_backup}")
        resultado = st_query_to_snowflake_and_return_dataframe(query, sf_config)
        print("✅ Copia creada exitosamente.")
        return resultado
    except Exception as e:
        print(f"❌ Error al crear la copia de seguridad: {e}")
        return None
    
# VERIFICIACION EXISTENCIA DE TABLA Y CONTEO DE REGISTROS  ------------------------------------------------------------

def verificar_existencia_y_conteo_tabla(sf_config, database, schema, table):
    """
    Verifica si una tabla existe en Snowflake y cuántos registros tiene.
    
     Args:
        sf_config (dict): Configuración de conexión a Snowflake.
        database (str): Nombre de la base de datos.
        schema (str): Nombre del esquema.
        table (str): Nombre de la tabla.
    """
    try:
        # Verificar existencia de la tabla
        query_existencia = f"""
        SELECT COUNT(*) AS EXISTE
        FROM {database}.INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = '{schema}'
          AND TABLE_NAME = '{table}';
        """
        resultado_existencia = st_query_to_snowflake_and_return_dataframe(query_existencia, sf_config)

        if resultado_existencia['EXISTE'][0] == 1:
            # Si existe, contamos los registros
            query_conteo = f"""
            SELECT COUNT(*) AS REGISTROS
            FROM {database}.{schema}.{table};
            """
            resultado_conteo = st_query_to_snowflake_and_return_dataframe(query_conteo, sf_config)
            registros = int(resultado_conteo['REGISTROS'][0])
            print(f"✅ La tabla '{table}' EXISTE y contiene un total de {registros:,} REGISTROS.")
            return registros
        else:
            print(f"❌ La tabla '{table}' NO EXISTE en el esquema {schema}.")
            return None
    except Exception as e:
        print(f"⚠️ Error al verificar la tabla '{table}': {e}")
        return None

# ELIMINAR REGISTROS PARA FECHAS REPROCESO (fechas_proceso)  ----------------------------------------------------------

def eliminar_registros_por_fechas_proceso(sf_config, database, schema, table, fechas_proceso):
    """
    Elimina registros de una tabla en Snowflake cuyo campo FECHA_PROCESO esté en la lista proporcionada.

    Args:
        sf_config (dict): Configuración de conexión a Snowflake.
        database (str): Nombre de la base de datos.
        schema (str): Nombre del esquema.
        table (str): Nombre de la tabla.
        fechas_proceso (list): Lista de enteros con las fechas a eliminar (formato AAMM).

    Returns:
        pd.DataFrame o None: Resultado de la operación o None si hubo error.
    """
    try:
        if not fechas_proceso:
            print("⚠️ La lista de fechas_proceso está vacía. No se ejecutó ningún DELETE.")
            return None

        fechas_str = ', '.join(str(f) for f in fechas_proceso)

        query = f"""
        DELETE FROM {database}.{schema}.{table}
        WHERE FECHA_PROCESO IN ({fechas_str});
        """

        print(f"🗑 Eliminando registros para FECHA_PROCESO en: {fechas_str}")
        resultado = st_query_to_snowflake_and_return_dataframe(query, sf_config)
        print("✅ Registros eliminados correctamente.")
        return resultado

    except Exception as e:
        print(f"❌ Error al eliminar registros: {e}")
        return None
    
# VERIFICAR REGISTROS ELIMINADOS (desde backup)  ----------------------------------------------------------------------

def verificar_registros_eliminados(sf_config, database, schema, tabla_backup, fechas_proceso):
    """
    Verifica cuántos registros con valores específicos de FECHA_PROCESO aún existen en la tabla de respaldo.

    Args:
        sf_config (dict): Configuración de conexión a Snowflake.
        database (str): Nombre de la base de datos.
        schema (str): Nombre del esquema.
        tabla_backup (str): Nombre de la tabla backup a consultar.
        fechas_proceso (list): Lista de enteros con los valores de FECHA_PROCESO a verificar.

    Returns:
        int: Número de registros encontrados con las fechas especificadas.
    """
    if not fechas_proceso:
        print("⚠️ La lista de fechas_proceso está vacía. No se puede realizar la verificación.")
        return 0

    try:
        fechas_str = ', '.join(str(f) for f in fechas_proceso)

        query = f"""
        SELECT COUNT(*) AS REGISTROS_ENCONTRADOS
        FROM {database}.{schema}.{tabla_backup}
        WHERE FECHA_PROCESO IN ({fechas_str});
        """

        print(f"🔎 Verificando registros eliminados con FECHA_PROCESO en: {fechas_str}")
        resultado = st_query_to_snowflake_and_return_dataframe(query, sf_config)

        cantidad = int(resultado.iloc[0]["REGISTROS_ENCONTRADOS"])
        print(f"📦 Se encontraron **{cantidad:,}** registros en el backup con esas fechas.")
        return cantidad

    except Exception as e:
        print(f"❌ Error al verificar registros eliminados: {e}")
        return None

# VERIFICAR REGISTROS RESTANTES (desde original)  ---------------------------------------------------------------------

def verificar_registros_restantes(sf_config, database, schema, tabla):
    """
    Verifica cuántos registros permanecen en la tabla principal después de la eliminación.

    Args:
        sf_config (dict): Configuración de conexión a Snowflake.
        database (str): Nombre de la base de datos.
        schema (str): Nombre del esquema.
        tabla (str): Nombre de la tabla principal.

    Returns:
        int: Número de registros restantes.
    """
    query = f"""
    SELECT COUNT(*) AS REGISTROS_RESTANTES
    FROM {database}.{schema}.{tabla};
    """
    try:
        resultado = st_query_to_snowflake_and_return_dataframe(query, sf_config)
        registros_restantes = int(resultado['REGISTROS_RESTANTES'].iloc[0])
        print(f"📊 Registros restantes en la tabla principal: {registros_restantes:,}")
        return registros_restantes
    except Exception as e:
        print(f"❌ Error al verificar los registros restantes: {e}")
        return None

# CONSULTA EXPORTACIONES POR MES SEGUN FECHA_VALIDACION ---------------------------------------------------------------

import pandas as pd

def exportaciones_por_mes_fecha_proceso(sf_config, database, schema, tabla, fechas_proceso):
    """
    Consulta los datos de exportaciones y ajusta el formato final en pandas.
    Este es el método más directo y eficiente.

    Parámetros:
    - sf_config: configuración de Snowflake.
    - database, schema, tabla: referencias a la tabla principal.
    - fechas_proceso: lista de fechas_proceso a incluir.

    Retorna:
    - DataFrame con el formato y tipos de datos correctos.
    """
    try:
        if not fechas_proceso:
            print("⚠️ No se proporcionaron fechas_proceso. Retornando DataFrame vacío.")
            return pd.DataFrame()

        fechas_str = ', '.join(map(str, fechas_proceso))

        # Paso 1: Consulta SQL mínima para traer los datos necesarios, renombrando columnas.
        query = f"""
        SELECT
            "FECHA_PROCESO",
            SUM("VALOR_FOB_USD") AS FOB_USD,
            SUM("PESO_NETO_KGS") AS PESO_NETO_KGM,
            COUNT(*) AS REGISTROS
        FROM
            {database}.{schema}.{tabla}
        WHERE
            "FECHA_PROCESO" IN ({fechas_str})
        GROUP BY
            "FECHA_PROCESO"
        ORDER BY
            "FECHA_PROCESO" ASC;
        """

        df_resultado = st_query_to_snowflake_and_return_dataframe(query, sf_config, limit=None)

        # Paso 2: Transformación final en Pandas.
        if not df_resultado.empty:
            # Renombrar la columna de fecha
            df_resultado.rename(columns={'FECHA_PROCESO': 'FECHA'}, inplace=True)
            
            # Convertir la columna FECHA de float/decimal (ej: 202412.0) a entero (202412)
            df_resultado['FECHA'] = df_resultado['FECHA'].astype(int)

            # Asegurar el orden de las columnas para que coincida exactamente
            df_resultado = df_resultado[['FECHA', 'FOB_USD', 'PESO_NETO_KGM', 'REGISTROS']]

            print("📈 Datos obtenidos y formateados eficientemente.")
        
        return df_resultado

    except Exception as e:
        print(f"❌ Error al obtener y formatear datos de exportaciones: {e}")
        return pd.DataFrame()