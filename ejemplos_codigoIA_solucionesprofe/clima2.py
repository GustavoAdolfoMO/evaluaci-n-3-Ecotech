from datetime import datetime

import requests


URL = "https://api.open-meteo.com/v1/forecast"
PARAMETROS = {
    "latitude": -38.7363,
    "longitude": -72.5974,
    "current": "temperature_2m,relative_humidity_2m,weather_code",
    "timezone": "America/Santiago",
}

ESTADOS = {
    0: "Despejado", 1: "Mayormente despejado", 2: "Parcialmente nublado",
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
    99: "Tormenta con granizo intenso",
}


def consultar_clima():
    """Consulta Open-Meteo y devuelve los datos para el informe."""
    respuesta = requests.get(URL, params=PARAMETROS, timeout=10)
    respuesta.raise_for_status()
    actual = respuesta.json()["current"]

    temperatura = actual["temperature_2m"]
    humedad = actual["relative_humidity_2m"]
    if type(temperatura) not in (int, float):
        raise ValueError("Temperatura inválida")
    if type(humedad) not in (int, float) or not 0 <= humedad <= 100:
        raise ValueError("Humedad inválida")

    return {
        "fecha_hora": datetime.fromisoformat(actual["time"]),
        "temperatura": temperatura,
        "humedad": humedad,
        "estado": ESTADOS.get(actual["weather_code"], "Sin descripción"),
    }


def clima():
    """Muestra el informe actual de Temuco cuando se llama a la función."""
    try:
        datos = consultar_clima()
    except requests.RequestException:
        print("No se pudo obtener la respuesta de Open-Meteo. Intenta nuevamente.")
        return
    except (KeyError, TypeError, ValueError):
        print("Los datos del clima están incompletos o tienen un formato inválido.")
        return

    print("INFORME DEL CLIMA DE TEMUCO")
    print(f"Fecha y hora local del dato: {datos['fecha_hora']:%d/%m/%Y %H:%M}")
    print(f"Temperatura: {datos['temperatura']} °C")
    print(f"Humedad: {datos['humedad']} %")
    print(f"Estado del tiempo: {datos['estado']}")


# Permite probar el archivo directamente desde VS Code.
if __name__ == "__main__":
    clima()