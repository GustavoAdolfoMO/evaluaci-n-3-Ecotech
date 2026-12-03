from conexion import conectar


def crear_tabla_clima():
    conexion = conectar()

    try:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS consultas_clima (
                id INTEGER PRIMARY KEY,
                ciudad TEXT NOT NULL,
                temperatura_c REAL NOT NULL,
                estado_tiempo TEXT NOT NULL,
                humedad INTEGER NOT NULL CHECK (humedad BETWEEN 0 AND 100),
                fecha_consulta_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conexion.commit()
        print("Tabla consultas_clima lista.")

    finally:
        conexion.close()


if __name__ == "__main__":
    crear_tabla_clima()