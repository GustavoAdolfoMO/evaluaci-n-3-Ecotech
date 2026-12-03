"""Eva3EcoTech. Ejecutar con Python 3 y las dependencias requests y bcrypt."""
import getpass
import math
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

import bcrypt
import requests

# __file__ apunta a este programa aunque VS Code lo ejecute desde otra carpeta.
RUTA_BD = Path(__file__).resolve().with_name("ecotech.db")
URL = "https://api.open-meteo.com/v1/forecast"
#los parametros los obtengo del json de prueba que me dio open-meteo, en el link: https://open-meteo.com/en/docs#api_form
PARAMETROS = {
  "latitude": -38.76977,
  "longitude": -72.56482,
  "current": "temperature_2m,relative_humidity_2m,weather_code",
  "timezone": "America/Santiago",
}
#LOS ESTADOS LOS OBTENGO DE LA DOCUMENTACION DE OPEN-METEO, EN EL LINK: https://open-meteo.com/en/docs#api_form
ESTADOS = {  0: "Despejado", 1: "Mayormente despejado", 2: "Parcialmente nublado",
    3: "Cubierto", 45: "Niebla", 48: "Niebla con escarcha",
    51: "Llovizna ligera", 53: "Llovizna moderada", 55: "Llovizna intensa",
    56: "Llovizna helada ligera", 57: "Llovizna helada intensa",
    61: "Lluvia ligera", 63: "Lluvia moderada", 65: "Lluvia intensa",
    66: "Lluvia helada ligera", 67: "Lluvia helada intensa",
    71: "Nevada ligera", 73: "Nevada moderada", 75: "Nevada intensa",
    77: "Granos de nieve", 80: "Chubascos ligeros", 81: "Chubascos moderados",
    82: "Chubascos intensos", 85: "Chubascos de nieve ligeros",
    86: "Chubascos de nieve intensos", 95: "Tormenta eléctrica",
    96: "Tormenta con granizo ligero", 97: "Tormenta eléctrica intensa",
    99: "Tormenta con granizo intenso",} 


URL_DOLAR = "https://indicadores.cl/api/v1/dolar.json"
URL_EURO = "https://indicadores.cl/api/v1/euro.json"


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
        columnas = {fila[1] for fila in bd.execute("PRAGMA table_info(consultas_clima)")}
        if "usuario_id" not in columnas:
            bd.execute("ALTER TABLE consultas_clima ADD COLUMN usuario_id INTEGER REFERENCES usuarios(id)")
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
            bd.execute("INSERT INTO usuarios (usuario, password_hash, rol) VALUES (?, ?, 'usuario')", (usuario, hash_clave))
    except sqlite3.IntegrityError:
        print("Ese usuario ya existe.")
    else:
        print("Usuario registrado. Ya puedes iniciar sesión.")


def login(bd):
    usuario, clave = credenciales()
    fila = bd.execute("SELECT id, password_hash FROM usuarios WHERE usuario = ?",
                      (usuario,)).fetchone()
    if fila and bcrypt.checkpw(clave, fila[1]):
        return fila[0]  # El menú recibe la identidad que acabamos de verificar.
    print("Usuario o contraseña incorrectos.")
    return None


def obtener_json(url, parametros=None):
    respuesta = requests.get(url, params=parametros, timeout=10)
    respuesta.raise_for_status()
    datos = respuesta.json()
    if not isinstance(datos, dict):
        raise ValueError("La API devolvió una estructura inesperada.")
    return datos


def consultar_clima():
    datos = obtener_json(URL, PARAMETROS)["current"]
    temperatura, humedad = datos["temperature_2m"], datos["relative_humidity_2m"]
    if type(temperatura) not in (int, float) or not -50 <= temperatura <= 50:
        raise ValueError("Temperatura inválida.")
    if type(humedad) not in (int, float) or not 0 <= humedad <= 100:
        raise ValueError("Humedad inválida.")
    codigo = datos["weather_code"]
    if type(codigo) is not int or codigo not in ESTADOS:
        raise ValueError("Código del clima inválido.")
    fecha = datetime.fromisoformat(datos["time"])
    return fecha.isoformat(timespec="minutes"), temperatura, humedad, ESTADOS[codigo]


def consultar_indicador(url, moneda):
    datos = obtener_json(url)
    valor = datos["valor"]
    fecha = date.fromisoformat(datos["fecha"])
    if (datos.get("indicador") != moneda or fecha > date.today()
            or type(valor) not in (int, float) or not math.isfinite(valor) or valor <= 0):
        raise ValueError("La cotización recibida es inválida.")
    return fecha.isoformat(), valor


def guardar_consulta(bd, usuario, opcion):
    # Las dos fechas responden preguntas distintas: cuándo consulté y de cuándo es el dato.
    # SQLite asigna fecha_consulta_utc al insertar, mediante CURRENT_TIMESTAMP.
    if opcion == "1":
        fecha, temperatura, humedad, estado = consultar_clima()
        with bd:
            bd.execute("""INSERT INTO consultas_clima
                (usuario_id, fuente, ciudad, fecha_dato, temperatura_c, humedad, estado_tiempo)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (usuario, URL, "Temuco", fecha, temperatura, humedad, estado))
        print(f"Temuco · {fecha} · {temperatura} °C · {humedad} % · {estado}")
    else:
        # Consultamos primero. Si una API falla, evitamos guardar el informe a medias.
        filas = []
        for moneda, url in (("dolar", URL_DOLAR), ("euro", URL_EURO)):
            fecha, valor = consultar_indicador(url, moneda)
            filas.append((usuario, url, moneda, fecha, valor))
        # executemany repite el INSERT. El bloque confirma ambas filas juntas.
        with bd:
            bd.executemany("""INSERT INTO consultas_divisas
                (usuario_id, fuente, moneda, fecha_dato, valor_clp)
                VALUES (?, ?, ?, ?, ?)""", filas)
        for _, _, moneda, fecha, valor in filas:
            print(f"{moneda.upper()} · {fecha} · {valor} CLP")
    print("Consulta guardada.")


def mostrar_historial(bd, usuario):
    # SELECT lee SQLite. WHERE limita la lectura a la cuenta que inició sesión.
    # UNION ALL reúne ambos historiales. NULL ocupa los campos que no corresponden.
    filas = bd.execute("""SELECT fecha_consulta_utc, fuente, ciudad, fecha_dato,
                                 temperatura_c, humedad, estado_tiempo, NULL AS valor_clp
                          FROM consultas_clima WHERE usuario_id = ?
                          UNION ALL
                          SELECT fecha_consulta_utc, fuente, moneda, fecha_dato,
                                 NULL, NULL, NULL, valor_clp
                          FROM consultas_divisas WHERE usuario_id = ?
                          ORDER BY fecha_consulta_utc DESC""", (usuario, usuario))
    hay_registros = False
    for momento, fuente, tipo, fecha, temperatura, humedad, estado, valor in filas:
        hay_registros = True
        detalle = f"{valor} CLP" if valor is not None else f"{temperatura} °C · {humedad} % · {estado}"
        print(f"Consulta: {momento} UTC | {tipo}: {detalle} | Dato: {fecha} | Fuente: {fuente}")
    if not hay_registros:
        print("Todavía no tienes consultas guardadas.")


def menu(bd):
    usuario = None
    continuar = True
    while continuar:
        try:
            if usuario is None:
                opcion = input("\n1 Registrar usuario | 2 Iniciar sesión | 0 Salir: ").strip()
                if opcion == "1":
                    registrar(bd)
                elif opcion == "2":
                    usuario = login(bd)
                elif opcion == "0":
                    continuar = False
                else:
                    print("Opción inválida.")
            else:
                opcion = input("\n1 Consultar y guardar clima | 2 Consultar y guardar divisas"
                               " | 3 Ver mi historial | 0 Cerrar sesión: ").strip()
                if opcion in ("1", "2"):
                    guardar_consulta(bd, usuario, opcion)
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
        print("Revisa la ruta de tu base existente, los permisos y la estructura de las tablas.")
    except (KeyboardInterrupt, EOFError):
        print("\nSesión finalizada.")


if __name__ == "__main__":
    main()

# Pruebas de integración realizadas sobre una copia de ecotech.db:
# 1. Preparé las tablas dos veces: se conservaron las cantidades de usuarios y mediciones.
# 2. Registré un usuario de prueba y comprobé su contraseña con bcrypt.
# 3. Con respuestas simuladas de las APIs guardé clima, dólar y euro. Cerré
#    la conexión y volví a abrirla: el historial recuperó los tres resultados.
# 4. Consulté con otro identificador: no aparecieron los registros del usuario anterior.
