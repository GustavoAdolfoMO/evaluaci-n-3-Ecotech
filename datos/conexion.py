import sqlite3
from pathlib import Path


RUTA_BD = Path(__file__).with_name("ecotech.db")


def conectar():
    return sqlite3.connect(RUTA_BD)


if __name__ == "__main__":
    conexion = conectar()
    try:
        resultado = conexion.execute("SELECT 1").fetchone()
        print("Resultado de la consulta:", resultado[0])
        print("Ubicación de la base:", RUTA_BD.resolve())
    finally:
        conexion.close()