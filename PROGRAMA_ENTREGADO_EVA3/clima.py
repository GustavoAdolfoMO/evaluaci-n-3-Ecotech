from datetime import datetime

import requests

URL = "https://api.open-meteo.com/v1/forecast"
# los parametros los obtengo del json de prueba que me dio open-meteo, en el link: https://open-meteo.com/en/docs#api_form
PARAMETROS = {
    "latitude": -38.76977,
    "longitude": -72.56482,
    "current": "temperature_2m,relative_humidity_2m,weather_code",
    "timezone": "America/Santiago",
}
# LOS ESTADOS LOS OBTENGO DE LA DOCUMENTACION DE OPEN-METEO, EN EL LINK: https://open-meteo.com/en/docs#api_form
ESTADOS = {
    0: "Despejado",
    1: "Mayormente despejado",
    2: "Parcialmente nublado",
    3: "Cubierto",
    45: "Niebla",
    48: "Niebla con escarcha",
    51: "Llovizna ligera",
    53: "Llovizna moderada",
    55: "Llovizna intensa",
    56: "Llovizna helada ligera",
    57: "Llovizna helada intensa",
    61: "Lluvia ligera",
    63: "Lluvia moderada",
    65: "Lluvia intensa",
    66: "Lluvia helada ligera",
    67: "Lluvia helada intensa",
    71: "Nevada ligera",
    73: "Nevada moderada",
    75: "Nevada intensa",
    77: "Granos de nieve",
    80: "Chubascos ligeros",
    81: "Chubascos moderados",
    82: "Chubascos intensos",
    85: "Chubascos de nieve ligeros",
    86: "Chubascos de nieve intensos",
    95: "Tormenta eléctrica",
    96: "Tormenta con granizo ligero",
    97: "Tormenta eléctrica intensa",
    99: "Tormenta con granizo intenso",
}


def consultar_clima():
    # esta funcion consulta la api y devuelve los datos del clima para guardarlos.
    # timeout=10 limita el tiempo que esperamos por la respuesta.
    respuesta = requests.get(URL, params=PARAMETROS, timeout=10)
    # si la respuesta HTTP indica un error, esta linea lanza una excepcion.
    respuesta.raise_for_status()

    # convierto la respuesta a JSON y uso "current" para obtener las mediciones actuales.
    datos = respuesta.json()["current"]

    # obtengo la temperatura y la humedad desde los datos que entrego la API.
    temperatura, humedad = datos["temperature_2m"], datos["relative_humidity_2m"]

    # valido que la temperatura sea numerica y este dentro de un rango razonable.
    if type(temperatura) not in (int, float) or not -50 <= temperatura <= 50:
        raise ValueError("Temperatura inválida.")

    # valido que la humedad sea numerica y este entre 0 y 100 por ciento.
    if type(humedad) not in (int, float) or not 0 <= humedad <= 100:
        raise ValueError("Humedad inválida.")

    # obtengo el codigo del clima y compruebo que exista en el diccionario ESTADOS.
    codigo = datos["weather_code"]
    if type(codigo) is not int or codigo not in ESTADOS:
        raise ValueError("Código del clima inválido.")

    # convierto la fecha y hora de la API a datetime y la dejo con precision de minutos.
    fecha = datetime.fromisoformat(datos["time"])
    # devuelvo una tupla con la fecha, temperatura, humedad y descripcion del clima.
    return fecha.isoformat(timespec="minutes"), temperatura, humedad, ESTADOS[codigo]


def guardar_clima(bd, usuario):
    # consulto los datos y los separo para guardarlos en sus columnas.
    fecha, temperatura, humedad, estado = consultar_clima()

    # con "with bd" guardo los cambios si todo sale bien y revierto la transaccion si hay un error.
    with bd:
        bd.execute(
            """INSERT INTO consultas_clima
            (usuario_id, fuente, ciudad, fecha_dato, temperatura_c, humedad, estado_tiempo)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            # los signos ? reciben los valores sin pegarlos directamente al comando SQL.
            (usuario, URL, "Temuco", fecha, temperatura, humedad, estado),
        )
    # muestro los datos que se guardaron en la base de datos.
    print(f"Temuco · {fecha} · {temperatura} °C · {humedad} % · {estado}")
    print("Consulta guardada.")
