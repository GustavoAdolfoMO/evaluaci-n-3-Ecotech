import getpass
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import bcrypt
import requests

if __package__:
    from .CalcularDivisa import guardar_divisas
    from .clima import guardar_clima
else:
    from CalcularDivisa import guardar_divisas
    from clima import guardar_clima

# __file__ apunta a este programa aunque VS Code lo ejecute desde otra carpeta.
RUTA_BD = Path(__file__).resolve().with_name("ecotech.db")


def preparar_tablas(bd):
    # IF NOT EXISTS permite volver a abrir la base sin borrar el historial.
    bd.execute("PRAGMA foreign_keys = ON")
    with bd:
        # BEGIN protege toda la preparación, incluso si dos programas abren la base.
        bd.execute("BEGIN IMMEDIATE")
        bd.execute("""CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash BLOB NOT NULL, rol TEXT NOT NULL CHECK (rol IN ('admin', 'usuario'))
        )""")
        bd.execute("""CREATE TABLE IF NOT EXISTS consultas_clima (
            id INTEGER PRIMARY KEY, ciudad TEXT NOT NULL, temperatura_c REAL NOT NULL,
            estado_tiempo TEXT NOT NULL, humedad INTEGER NOT NULL CHECK (humedad BETWEEN 0 AND 100),
            fecha_consulta_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        # Tu tabla original ya guarda ciudad, medición y hora de consulta. Añadimos
        # solo lo que falta. Las filas antiguas pueden carecer de autor o fuente.
        columnas = {
            fila[1] for fila in bd.execute("PRAGMA table_info(consultas_clima)")
        }
        if "usuario_id" not in columnas:
            bd.execute(
                "ALTER TABLE consultas_clima ADD COLUMN usuario_id INTEGER REFERENCES usuarios(id)"
            )
        if "fuente" not in columnas:
            bd.execute("ALTER TABLE consultas_clima ADD COLUMN fuente TEXT")
        if "fecha_dato" not in columnas:
            bd.execute("ALTER TABLE consultas_clima ADD COLUMN fecha_dato TEXT")
        bd.execute("""CREATE TABLE IF NOT EXISTS consultas_divisas (
            id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
            moneda TEXT NOT NULL, valor_clp REAL NOT NULL CHECK (valor_clp > 0),
            fecha_dato TEXT NOT NULL, fuente TEXT NOT NULL,
            fecha_consulta_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")


def credenciales():
    usuario = input("Usuario (3 a 40 letras, números o _): ").strip()
    clave = getpass.getpass("Contraseña: ").encode("utf-8")
    # bcrypt trabaja con bytes. Validar la longitud evita truncar una contraseña.
    if not re.fullmatch(r"\w{3,40}", usuario) or not 1 <= len(clave) <= 72:
        raise ValueError("Revisa el usuario y la contraseña (entre 1 y 72 bytes).")
    return usuario, clave


def registrar(bd):
    usuario, clave = credenciales()
    hash_clave = bcrypt.hashpw(clave, bcrypt.gensalt())
    # El INSERT guarda los bytes del hash. Los signos ? reciben valores por separado.
    try:
        with bd:
            bd.execute(
                "INSERT INTO usuarios (usuario, password_hash, rol) VALUES (?, ?, 'usuario')",
                (usuario, hash_clave),
            )
    except sqlite3.IntegrityError:
        print("Ese usuario ya existe.")
    else:
        print("Usuario registrado. Ya puedes iniciar sesión.")


def login(bd):
    usuario, clave = credenciales()
    fila = bd.execute(
        "SELECT id, password_hash FROM usuarios WHERE usuario = ?", (usuario,)
    ).fetchone()
    if fila and bcrypt.checkpw(clave, fila[1]):
        return fila[0]  # El menú recibe la identidad que acabamos de verificar.
    print("Usuario o contraseña incorrectos.")
    return None


def mostrar_historial(bd, usuario):
    # SELECT lee SQLite. WHERE limita la lectura a la cuenta que inició sesión.
    # UNION ALL reúne ambos historiales. NULL ocupa los campos que no corresponden.
    filas = bd.execute(
        """SELECT fecha_consulta_utc, fuente, ciudad, fecha_dato,
                                 temperatura_c, humedad, estado_tiempo, NULL AS valor_clp
                          FROM consultas_clima WHERE usuario_id = ?
                          UNION ALL
                          SELECT fecha_consulta_utc, fuente, moneda, fecha_dato,
                                 NULL, NULL, NULL, valor_clp
                          FROM consultas_divisas WHERE usuario_id = ?
                          ORDER BY fecha_consulta_utc DESC""",
        (usuario, usuario),
    )
    hay_registros = False
    for momento, fuente, tipo, fecha, temperatura, humedad, estado, valor in filas:
        hay_registros = True
        detalle = (
            f"{valor} CLP"
            if valor is not None
            else f"{temperatura} °C · {humedad} % · {estado}"
        )
        print(
            f"Consulta: {momento} UTC | {tipo}: {detalle} | Dato: {fecha} | Fuente: {fuente}"
        )
    if not hay_registros:
        print("Todavía no tienes consultas guardadas.")


def menu(bd):
    usuario = None
    continuar = True
    while continuar:
        try:
            if usuario is None:
                opcion = input(
                    "\n1 Registrar usuario | 2 Iniciar sesión | 0 Salir: "
                ).strip()
                if opcion == "1":
                    registrar(bd)
                elif opcion == "2":
                    usuario = login(bd)
                elif opcion == "0":
                    continuar = False
                else:
                    print("Opción inválida.")
            else:
                opcion = input(
                    "\n1 Consultar y guardar clima | 2 Consultar divisas "
                    "y convertir USD/EUR <-> CLP"
                    " | 3 Ver mi historial | 0 Cerrar sesión: "
                ).strip()
                if opcion == "1":
                    guardar_clima(bd, usuario)
                elif opcion == "2":
                    guardar_divisas(bd, usuario)
                elif opcion == "3":
                    mostrar_historial(bd, usuario)
                elif opcion == "0":
                    usuario = None
                else:
                    print("Opción inválida.")
        except requests.Timeout:
            print("La API tardó demasiado. Puedes volver a intentar.")
        except requests.RequestException:
            print("Falló la consulta HTTP o la lectura de la respuesta.")
        except (ValueError, TypeError, KeyError):
            print("Datos inválidos. Revisa la entrada o vuelve a consultar la API.")
        except sqlite3.Error:
            print("No se pudo completar la operación en SQLite.")


def main():
    print("Base de datos:", RUTA_BD)
    try:
        # Igual que en conexion.py, abrimos ecotech.db junto al archivo del programa.
        with closing(sqlite3.connect(RUTA_BD)) as bd:
            preparar_tablas(bd)
            menu(bd)
    except sqlite3.Error:
        print(
            "Revisa la ruta de tu base existente, los permisos y la estructura de las tablas."
        )
    except (KeyboardInterrupt, EOFError):
        print("\nSesión finalizada.")


if __name__ == "__main__":
    main()
