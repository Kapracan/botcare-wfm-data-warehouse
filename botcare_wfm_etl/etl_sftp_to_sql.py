import os
import shutil
import glob
import pandas as pd
import pyodbc

# =========================================================================
# CONFIGURACIÓN DE RUTAS Y SQL SERVER
# =========================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INBOX_DIR = os.path.join(BASE_DIR, "sftp_inbox")
PROCESSED_DIR = os.path.join(BASE_DIR, "sftp_processed")
ERROR_DIR = os.path.join(BASE_DIR, "sftp_error")

# Ajusta SERVER si usas SQL Express (ej. r"localhost\SQLEXPRESS")
SERVER = "localhost"
DATABASE = "BotCare_WFM_DW"

# Usa "ODBC Driver 18 for SQL Server" si el 17 no está instalado
CONN_STR = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
    f"TrustServerCertificate=yes;"
)

COLUMNAS_ESPERADAS = [
    "fecha", "dia_operacion", "hora", "franja_intraday", "cola",
    "llamadas_pronosticadas", "llamadas_ofrecidas", "llamadas_contestadas",
    "llamadas_en_sla", "llamadas_abandonadas", "agentes_requeridos",
    "agentes_programados", "agentes_activos", "asa_seg", "aht_seg",
    "talk_time_seg", "hold_time_seg", "acw_seg", "shrinkage_pct",
    "occupancy_pct", "sla_pct", "estado_auditoria", "evento_dia", "presupuesto_gtq"
]

def procesar_archivos():
    # Asegurar que existan las carpetas
    for folder in [INBOX_DIR, PROCESSED_DIR, ERROR_DIR]:
        os.makedirs(folder, exist_ok=True)

    archivos = glob.glob(os.path.join(INBOX_DIR, "*.csv"))
    if not archivos:
        print("Buzón SFTP vacío. No hay archivos nuevos para procesar.")
        return

    conn = pyodbc.connect(CONN_STR)
    cursor = conn.cursor()
    cursor.fast_executemany = True  # Acelera la inserción masiva (bulk insert)

    for ruta_archivo in archivos:
        nombre_archivo = os.path.basename(ruta_archivo)
        print(f"\nProcesando: {nombre_archivo} ...")

        try:
            # 1. EXTRACT: Leer CSV respetando UTF-8 BOM
            df = pd.read_csv(ruta_archivo, encoding="utf-8-sig")

            # Validar estructura mínima antes de tocar la BD
            faltantes = [c for c in COLUMNAS_ESPERADAS if c not in df.columns]
            if faltantes:
                raise ValueError(f"Columnas faltantes en el CSV: {faltantes}")

            df = df[COLUMNAS_ESPERADAS]

            # 2. LOAD TO STAGING: Limpiar Staging e insertar en bloque
            cursor.execute("TRUNCATE TABLE dbo.stg_wfm_intraday;")

            placeholders = ", ".join(["?"] * len(COLUMNAS_ESPERADAS))
            insert_sql = f"INSERT INTO dbo.stg_wfm_intraday VALUES ({placeholders})"
            
            # Convertir DataFrame a lista de tuplas nativas de Python
            registros = [tuple(x) for x in df.to_numpy()]
            cursor.executemany(insert_sql, registros)
            conn.commit()
            print(f"  -> {len(registros):,} filas cargadas en Staging.")

            # 3. TRANSFORM & LOAD TO DW: Ejecutar Stored Procedure
            cursor.execute("EXEC dbo.sp_Procesar_WFM_Intraday @archivo_origen = ?", nombre_archivo)
            conn.commit()
            print("  -> Stored Procedure ejecutado (Star Schema actualizado).")

            # 4. MOVER A PROCESADOS
            shutil.move(ruta_archivo, os.path.join(PROCESSED_DIR, nombre_archivo))
            print(f"  -> Archivo movido a /sftp_processed/{nombre_archivo}")

        except Exception as e:
            conn.rollback()
            print(f"  [ERROR] Falló {nombre_archivo}: {e}")
            shutil.move(ruta_archivo, os.path.join(ERROR_DIR, nombre_archivo))
            print(f"  -> Archivo aislado en /sftp_error/{nombre_archivo}")

    cursor.close()
    conn.close()
    print("\nProceso ETL finalizado.")

if __name__ == "__main__":
    procesar_archivos()