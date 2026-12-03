"""Muestra la última cotización publicada del dólar y del euro."""

from datetime import date
from decimal import Decimal

import requests

URL_DOLAR = "https://indicadores.cl/api/v1/dolar.json"
URL_EURO = "https://indicadores.cl/api/v1/euro.json"


def consultar_moneda(url, indicador):
    # Cada archivo JSON contiene la fecha y el valor de una sola moneda.
    respuesta = requests.get(url, timeout=10)
    # Si el servidor informa un error HTTP, detenemos la lectura.
    respuesta.raise_for_status()
    # Pasamos el JSON a Python. Decimal conserva los decimales publicados.
    datos = respuesta.json(parse_float=Decimal)

    # Comprobamos que recibimos un diccionario de la moneda solicitada.
    if not isinstance(datos, dict) or datos.get("indicador") != indicador:
        raise ValueError(f"La respuesta no corresponde al indicador {indicador}.")

    # get devuelve None si falta el campo, que también se rechaza al validar.
    valor = datos.get("valor")
    if type(valor) not in (int, Decimal):
        raise ValueError(f"El valor de {indicador} debe ser numérico.")
    valor = Decimal(valor)
    if not valor.is_finite() or valor <= 0:
        raise ValueError(f"El valor de {indicador} debe ser positivo y finito.")

    # Convertimos el texto de la API en una fecha para poder compararla con hoy.
    try:
        fecha = date.fromisoformat(datos["fecha"])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"La fecha de {indicador} falta o es inválida.") from None
    if fecha > date.today():
        raise ValueError(f"La fecha de {indicador} es futura.")

    return {"fecha": fecha, "valor": valor}


def consultar_cotizaciones():
    # Reutilizamos la misma función cambiando la URL y el indicador esperado.
    dolar = consultar_moneda(URL_DOLAR, "dolar")
    euro = consultar_moneda(URL_EURO, "euro")
    return {
        "USD": (dolar["fecha"], dolar["valor"]),
        "EUR": (euro["fecha"], euro["valor"]),
    }


def divisas():
    """Consulta ambas monedas y muestra la fecha y el valor publicado de cada una."""
    # Si una consulta falla, el except correspondiente explica el problema.
    try:
        cotizaciones = consultar_cotizaciones()
    except requests.exceptions.JSONDecodeError:
        print("La API devolvió una respuesta JSON inválida.")
        return
    except requests.Timeout:
        print("La API tardó demasiado en responder. Vuelve a intentarlo.")
        return
    except requests.ConnectionError:
        print("ERROR: No se pudo conectar con Indicadores.cl.")
        return
    except requests.HTTPError as error:
        print("ERROR HTTP:", error.response.status_code)
        return
    except requests.RequestException as error:
        print("No se pudo consultar la API:", error)
        return
    except ValueError as error:
        print("Error en los datos recibidos:", error)
        return

    # Ambas cotizaciones ya están validadas antes de mostrar el informe.
    print("\nCOTIZACIONES EN PESOS CHILENOS")
    for moneda, (fecha, valor) in cotizaciones.items():
        # La coma decimal y el formato día/mes/año facilitan la lectura.
        precio = format(valor, "f").replace(".", ",")
        print(f"1 {moneda} = {precio} CLP  ({fecha:%d/%m/%Y})")


# Al ejecutar este archivo, se muestra el informe. Al importarlo, puedes llamar
# a divisas() desde la opción que elijas en tu programa general.
if __name__ == "__main__":
    divisas()
