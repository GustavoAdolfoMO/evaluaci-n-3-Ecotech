
import requests

URL = "https://api.openweathermap.org/data/2.5/weather"

PARAMETROS = {
    "id": 3870011,
    "appid": "COLOCA_AQUI_TU_APIKEY",
    "units": "metric",
    "lang": "es"
}


# Convertir grados a puntos cardinales
def obtener_punto_cardinal(grados):
    puntos = ["Norte", "Noreste", "Este", "Sureste", "Sur", "Suroeste", "Oeste", "Noroeste"]

    indice = int((grados + 22.5) / 45) % 8

    return puntos[indice]


def consultar_clima():
    try:
        # 1. Consultar la API con tiempo máximo de espera
        respuesta = requests.get(
            URL, params=PARAMETROS, timeout=10
        )

        # 2. Verificar respuesta HTTP
        respuesta.raise_for_status()

        # 3. Convertir la respuesta JSON
        datos = respuesta.json()

        # 4. Verificar estructura principal
        if not isinstance(datos, dict):
            raise ValueError("La respuesta no es un objeto JSON")

        if not isinstance(datos.get("main"), dict):
            raise ValueError("Faltan los datos meteorológicos")

        if not isinstance(datos.get("wind"), dict):
            raise ValueError("Faltan los datos del viento")

        if not isinstance(datos.get("weather"), list):
            raise ValueError("Faltan las condiciones del clima")

        if not datos["weather"]:
            raise ValueError("La lista de condiciones está vacía")

        if not isinstance(datos["weather"][0], dict):
            raise ValueError("Condición meteorológica inválida")

        # 5. Extraer los campos necesarios
        ciudad = datos["name"]
        condicion = datos["weather"][0]["description"]

        temperatura = datos["main"]["temp"]
        sensacion = datos["main"]["feels_like"]
        minima = datos["main"]["temp_min"]
        maxima = datos["main"]["temp_max"]
        humedad = datos["main"]["humidity"]
        presion = datos["main"]["pressure"]
        viento = datos["wind"]["speed"]

        # Obtener dirección del viento en grados
        direccion = datos["wind"].get("deg")

        # 6. Validar textos
        if not isinstance(ciudad, str) or not ciudad.strip():
            raise ValueError("Nombre de ciudad inválido")

        if not isinstance(condicion, str) or not condicion.strip():
            raise ValueError("Descripción del clima inválida")

        # 7. Validar valores numéricos
        valores = [
            temperatura, sensacion, minima, maxima,
            humedad, presion, viento
        ]

        for valor in valores:
            if type(valor) not in (int, float):
                raise ValueError("Se recibió un dato no numérico")

        # Validar dirección del viento, si está disponible
        if direccion is not None:
            if type(direccion) not in (int, float):
                raise ValueError("Dirección del viento no numérica")

            if not 0 <= direccion <= 360:
                raise ValueError("Dirección del viento fuera de rango")

        # 8. Validar rangos lógicos
        if not 0 <= humedad <= 100:
            raise ValueError("Humedad fuera de rango")

        if presion <= 0:
            raise ValueError("Presión atmosférica inválida")

        if viento < 0:
            raise ValueError("Velocidad del viento inválida")

        if minima > maxima:
            raise ValueError("Temperaturas mínima y máxima inconsistentes")

        # 9. Entregar datos validados
        return datos

    except requests.exceptions.Timeout:
        print("Error: el servidor tardó demasiado en responder.")

    except requests.exceptions.ConnectionError:
        print("Error: no fue posible conectar con el servidor.")

    except requests.exceptions.HTTPError as error:
        print("Error HTTP:", error.response.status_code)

    except requests.exceptions.JSONDecodeError:
        print("Error: la respuesta no contiene JSON válido.")

    except requests.exceptions.RequestException as error:
        print("Error al realizar la solicitud:", error)

    except (KeyError, IndexError, TypeError, ValueError) as error:
        print("Error en los datos recibidos:", error)

    return None


def mostrar_clima(datos):
    print("\nINFORME METEOROLÓGICO")
    print("-------------------------------")
    print("Ciudad:", datos["name"])
    print("Condición:", datos["weather"][0]["description"])
    print("Temperatura:", datos["main"]["temp"], "°C")
    print("Sensación térmica:", datos["main"]["feels_like"], "°C")
    print("Mínima:", datos["main"]["temp_min"], "°C")
    print("Máxima:", datos["main"]["temp_max"], "°C")
    print("Humedad:", datos["main"]["humidity"], "%")
    print("Presión:", datos["main"]["pressure"], "hPa")
    print("Viento:", datos["wind"]["speed"], "m/s")

    # Mostrar dirección del viento
    direccion = datos["wind"].get("deg")

    if direccion is not None:
        cardinal = obtener_punto_cardinal(direccion)
        print("Dirección del viento:", direccion, "°", cardinal)
    else:
        print("Dirección del viento: No disponible")


# Programa principal
# Consulta la API para obtener los datos del clima.
# Si la consulta fue exitosa y los datos son válidos, muestra el informe.
# Si ocurrió algún error, consultar_clima() ya lo informó y devuelve None,
# Que es precisamente lo que revisa el if, y así no se intenta mostrar información inválida.
datos = consultar_clima()

if datos is not None:
    mostrar_clima(datos)
