import requests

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

def consultar_clima(): #esta funcion consulta la api y me devuelve los datos del clima.
     respuesta = requests.get(URL, params=PARAMETROS, timeout=10) # request.get hace la consulta a la api, con los parametros que le paso y un tiempo de espera de 10 segundos.
     respuesta.raise_for_status() #si la respuesta es diferente a 200, lanza una excepcion.
     datos = respuesta.json()["current"] #convierto la respuesta json y utilizo current para obtener el clima
     
     temperatura = datos["temperature_2m"] #obtengo la temperatura y la guardo en el diccionario datos
     #validar que la temperatura sea un numero y un rango valido
     if type(temperatura) not in (int, float) or not -50 <= temperatura <= 50:
         raise ValueError("Temperatura inválida")
     
     humedad = datos["relative_humidity_2m"] #obtengo la humedad y la guardo en el diccionario datos
     #validar que la humedad sea un numero y un rango valido
     if type(humedad) not in (int, float) or not 0 <= humedad <= 100:
         raise ValueError("Humedad inválida")

     codigo_clima = datos["weather_code"]# obtengo el codigo del clima y la guardo en el diccionario datos
     #validar que el codigo del clima sea un numero
     if type(codigo_clima) not in (int, float):
         raise ValueError("Código del clima inválido")
    # si todo es correcto, devuelvo un diccionario con los datos del clima  
     return {
         "fecha_hora": datos["time"],
         "temperatura": temperatura,
         "humedad": humedad,
         "estado": ESTADOS.get(codigo_clima, "Sin descripción"),
     }
def clima(): # metodo que muestra el informe actual de temuco.
    try: 
        datos = consultar_clima()#consulta la api y me devuelve los datos del clima.
        #validamos los datos si hay error muestra un mensaje de lo contrario muestra los datos del clima
    except requests.exceptions.Timeout:
        print("ERROR: Open-Meteo ha tardado demasiado en responder.")
    except requests.exceptions.ConnectionError:
        print("ERROR: No se pudo conectar con Open-Meteo.")
    except requests.exceptions.HTTPError as error:
        print("ERROR HTTP:", error.response.status_code)
    except requests.exceptions.JSONDecodeError:
        print("ERROR: La respuesta de Open-Meteo no contiene JSON válido.")
    except requests.exceptions.RequestException as error:
        print("ERROR al realizar la solicitud a Open-Meteo:", error)
    except (KeyError, IndexError, TypeError, ValueError) as error:
        print("ERROR en los datos recibidos de Open-Meteo:", error)
    else:
        # si no hay errores, muestro los datos del clima
        print("Informe actual del clima en Temuco:")
        print(f"Fecha y hora de ultima medición: {datos['fecha_hora']}")
        print(f"Temperatura: {datos['temperatura']} °C")
        print(f"Humedad: {datos['humedad']} %")
        print(f"Estado del clima: {datos['estado']}")


if __name__ == "__main__":
    clima()
    
    