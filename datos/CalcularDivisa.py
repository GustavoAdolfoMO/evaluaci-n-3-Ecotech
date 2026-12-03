import math
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

import requests

# estas son las direcciones que uso para consultar el dolar y el euro.
URL_DOLAR = "https://indicadores.cl/api/v1/dolar.json"
URL_EURO = "https://indicadores.cl/api/v1/euro.json"


def consultar_indicador(url, moneda):
    # consulto la API de la moneda indicada y espero como maximo 10 segundos.
    respuesta = requests.get(url, timeout=10)
    # compruebo el estado HTTP antes de leer la respuesta.
    respuesta.raise_for_status()

    # convierto el JSON en datos de Python.
    datos = respuesta.json()

    # verifico que la API devuelva un diccionario y la moneda que solicite.
    if not isinstance(datos, dict):
        raise ValueError("Respuesta inválida del indicador.")  # noqa: TRY004

    # obtengo el valor y la fecha publicados por la API.
    valor = datos["valor"]
    fecha = date.fromisoformat(datos["fecha"])

    # compruebo que la respuesta sea de la moneda correcta, que la fecha
    # no sea futura y que el valor sea numerico, finito y positivo.
    if (
        datos.get("indicador") != moneda
        or fecha > date.today()
        or type(valor) not in (int, float)
        or not math.isfinite(valor)
        or valor <= 0
    ):
        raise ValueError("La cotización recibida es inválida.")
    # devuelvo la fecha y el valor para mostrarlos, guardarlos o convertirlos.
    return fecha.isoformat(), valor


def leer_monto(texto):
    # acepto coma o punto para los centavos, pero no separadores de miles.
    if not re.fullmatch(r"[0-9]+([.,][0-9]{1,2})?", texto):
        raise ValueError(
            "Ingresa un monto positivo, sin separadores de miles, con hasta dos decimales."
        )
    monto = Decimal(texto.replace(",", "."))
    if monto <= 0:
        raise ValueError("El monto debe ser mayor que cero.")
    return monto


def leer_cotizacion(cotizacion):
    try:
        tasa = Decimal(str(cotizacion))
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError("La cotización no es válida.") from error
    if not tasa.is_finite() or tasa <= 0:
        raise ValueError("La cotización debe ser positiva y finita.")
    return tasa


def convertir_a_pesos(texto, cotizacion):
    # convierto USD o EUR a CLP multiplicando por los pesos que vale una unidad.
    # uso Decimal para evitar errores de precision propios de los float.
    monto = leer_monto(texto)
    # multiplico por la cotizacion y redondeo al peso mas cercano.
    with localcontext() as contexto:
        tasa = leer_cotizacion(cotizacion)
        # aumento la precision para que la multiplicacion no pierda decimales.
        contexto.prec = len(monto.as_tuple().digits) + len(tasa.as_tuple().digits)
        return (monto * tasa).to_integral_value(rounding=ROUND_HALF_UP)


def convertir_a_divisa(texto, cotizacion):
    # convierto CLP a USD o EUR dividiendo por los pesos que vale una unidad.
    # la cantidad resultante se redondea a dos decimales de la divisa.
    monto = leer_monto(texto)
    with localcontext() as contexto:
        tasa = leer_cotizacion(cotizacion)
        contexto.prec = max(
            28,
            len(monto.as_tuple().digits) + len(tasa.as_tuple().digits) + 10,
        )
        return (monto / tasa).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )


def guardar_divisas(bd, usuario):
    # consulto ambas monedas antes de guardar. Si alguna API falla, no guardo
    # solo una parte del informe.
    filas = []
    for moneda, url in (("dolar", URL_DOLAR), ("euro", URL_EURO)):
        fecha, valor = consultar_indicador(url, moneda)
        filas.append((usuario, url, moneda, fecha, valor))
    # executemany repite el INSERT para las dos monedas.
    # con "with bd" guardo ambas filas juntas o revierto la transaccion si falla.
    with bd:
        bd.executemany(
            """INSERT INTO consultas_divisas
            (usuario_id, fuente, moneda, fecha_dato, valor_clp)
            VALUES (?, ?, ?, ?, ?)""",
            filas,
        )

    # muestro las cotizaciones que acabo de guardar.
    for _, _, moneda, fecha, valor in filas:
        print(f"{moneda.upper()} · {fecha} · {valor} CLP")

    print("Consulta guardada.")
    # guardo las tasas consultadas para que la conversion use esos mismos valores.
    tasas = {"USD": filas[0][-1], "EUR": filas[1][-1]}

    # pido la moneda que el usuario quiere convertir. Enter permite volver al menu.
    moneda = (
        input("Para convertir escribe USD o EUR (Enter para volver): ").strip().upper()
    )

    # sigo preguntando hasta que el usuario presione Enter.
    while moneda:
        if moneda in tasas:
            direccion = input(
                "1. Convertir "
                + moneda
                + " a CLP | 2. Convertir CLP a "
                + moneda
                + ": "
            ).strip()
            if direccion not in ("1", "2"):
                print("Selecciona 1 o 2.")
            else:
                unidad = moneda if direccion == "1" else "CLP"
                texto = input(f"Monto en {unidad} (ej. 25,50): ").strip()
                try:
                    if direccion == "1":
                        # multiplico para convertir la divisa extranjera a pesos.
                        total = convertir_a_pesos(texto, tasas[moneda])
                        formato = format(total, ",f").replace(",", ".")
                        print(f"{texto} {moneda} equivalen a {formato} CLP.")
                    else:
                        # divido para convertir pesos chilenos a la divisa elegida.
                        total = convertir_a_divisa(texto, tasas[moneda])
                        formato = format(total, ".2f").replace(".", ",")
                        print(f"{texto} CLP equivalen a {formato} {moneda}.")
                except ValueError as error:
                    print(error)
        else:
            print("Selecciona USD o EUR.")
        # pregunto si quiere hacer otra conversion o volver al menu.
        moneda = (
            input("Otra conversión: USD, EUR o Enter para volver: ").strip().upper()
        )
