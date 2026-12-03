import math
from datetime import date

import requests

URL_DOLAR = "https://indicadores.cl/api/v1/dolar.json"
URL_EURO = "https://indicadores.cl/api/v1/euro.json"


def consultar_indicador(url, divisa):
    """Obtiene y valida una cotización; devuelve (fecha, valor) o None si falla."""
    try:
        respuesta = requests.get(url, timeout=10)

        # comprobar el estado HTTP antes de leer JSON.
        respuesta.raise_for_status()

        #  convertir JSON y validar su estructura.
        datos = respuesta.json()
        if not isinstance(datos, dict):
            raise TypeError("La respuesta JSON no es un objeto.")
        if "fecha" not in datos or "valor" not in datos:
            raise ValueError("Faltan campos 'fecha' o 'valor'.")

        valor = datos["valor"]
        if type(valor) not in (int, float):
            raise TypeError(
                f"El valor del {divisa} debe ser un número positivo y finito."
            )
        if not math.isfinite(valor) or valor <= 0:
            raise ValueError(
                f"El valor del {divisa} debe ser un número positivo y finito."
            )

        # verificar formato y validez de la fecha.
        fecha_texto = datos["fecha"]
        if not isinstance(fecha_texto, str):
            raise ValueError(  # noqa: TRY004
                "La fecha debe ser texto en formato AAAA-MM-DD."
            )  # comprueba que la fecha sea texto sini lanza un error
        try:
            fecha_cotizacion = date.fromisoformat(fecha_texto)
        except ValueError:
            raise ValueError("La fecha no es válida (formato esperado: AAAA-MM-DD).")

        if fecha_cotizacion > date.today():
            raise ValueError("La fecha de cotización no puede ser futura.")

        return fecha_cotizacion, valor

    # varios except para capturar los errores de la api y mostrar un mensaje de error correspondiente
    except requests.exceptions.Timeout:
        print(
            f"Error: la API del {divisa} tardó más de 10 segundos en responder."
        )  # si la api tarda mas de 10 segundos en responder, muestra un mensaje de error
    except requests.exceptions.ConnectionError:
        print(
            f"Error: no fue posible consultar la API del {divisa}."
        )  # si no se puede conectar a la api, muestra un mensaje de error
    except requests.exceptions.HTTPError as error:
        print(
            f"Error HTTP al consultar el {divisa}:", error.response.status_code
        )  # si la api devuelve un error http, muestra el codigo de error
    except requests.exceptions.JSONDecodeError:
        print(
            f"Error: la API del {divisa} no devolvió un JSON válido."
        )  # si la api devuelve un json invalido, muestra un mensaje de error
    except requests.exceptions.RequestException as error:
        print(f"Error al consultar el {divisa}:", error)
    except (TypeError, ValueError) as error:
        print("Error en los datos recibidos:", error)

    return None


def consultar_dolar():
    """Obtiene la cotización del dólar."""
    return consultar_indicador(URL_DOLAR, "dólar")


def consultar_euro():
    """Obtiene la cotización del euro."""
    return consultar_indicador(URL_EURO, "euro")


def mostrar_cotizacion(nombre, resultado):
    """Muestra el valor y la fecha de una cotización válida."""
    if resultado is None:
        return

    fecha_cotizacion, valor = (
        resultado  # separa la fecha y el valor de la cotizacion en dos variables
    )
    if fecha_cotizacion == date.today():
        print(f"Cotización del {nombre} de hoy:", fecha_cotizacion)
        # compara la fecha de la cotización con la fecha actual. Si coinciden, informa que es de hoy si no, indica que es la última disponible.
    else:
        print(f"Última cotización disponible del {nombre}:", fecha_cotizacion)
    print(
        f"{nombre.capitalize()} observado: $", valor
    )  # pone en mayuscula la primera letra del nombre de la divisa y muestra el valor de la cotizacion


def main():
    """Consulta y muestra la cotización del dólar y del euro."""
    mostrar_cotizacion("dólar", consultar_dolar())
    mostrar_cotizacion("euro", consultar_euro())


if __name__ == "__main__":
    main()
