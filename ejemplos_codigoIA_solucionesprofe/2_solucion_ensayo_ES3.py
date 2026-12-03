# TI3021 - Ensayo de Evaluación ES3
# Instalación: python -m pip install requests bcrypt
# Ejecutar desde la carpeta del ejercicio.
# sqlite3 permite crear y consultar una base de datos local sin servidor.
import sqlite3
# requests permite realizar solicitudes HTTP y procesar la respuesta de la API.
import requests
# bcrypt genera y verifica hashes de contraseñas; no permite recuperar la clave original.
import bcrypt
# math permite comprobar que los números recibidos sean finitos.
import math
# datetime y date permiten validar períodos y registrar la fecha y hora de consulta.
from datetime import datetime, date
# getpass solicita la contraseña sin mostrarla en una terminal compatible.
from getpass import getpass

# Centralizamos la ruta de la base de datos y la URL para facilitar su mantenimiento.
BD = 'ensayo_es3.db'
API = 'https://indicadores.cl/api/v1/hoy.json'


# 1. PREPARACIÓN DE LA BASE DE DATOS
# Crea las tablas y el usuario inicial si aún no existen. Retorna True si todo resulta
# correctamente, o False si el programa no puede iniciar de forma segura.
def preparar_bd():
    # Inicializamos la conexión antes de try para saber si llegó a abrirse.
    conexion = None
    try:
        # Abre la base SQLite; si el archivo no existe, SQLite lo crea.
        conexion = sqlite3.connect(BD)
        # El cursor permite enviar instrucciones SQL y recuperar sus resultados.
        cursor = conexion.cursor()
        # IF NOT EXISTS evita recrear la tabla y perder datos al reiniciar.
        # BLOB almacena el hash de bcrypt como bytes; nombre identifica al usuario.
        cursor.execute('''CREATE TABLE IF NOT EXISTS usuario (
            nombre TEXT PRIMARY KEY, hash BLOB NOT NULL)''')
        # La segunda tabla almacena el historial, incluyendo el período del indicador,
        # el momento del registro, el usuario responsable y la fuente de los datos.
        cursor.execute('''CREATE TABLE IF NOT EXISTS consulta (
            id INTEGER PRIMARY KEY, usuario TEXT NOT NULL,
            indicador TEXT NOT NULL, fecha_valor TEXT NOT NULL,
            valor REAL NOT NULL, fecha_consulta TEXT NOT NULL,
            fuente TEXT NOT NULL)''')
        # Consultamos si el usuario inicial existe. El marcador ? recibe un valor aparte.
        cursor.execute('SELECT nombre FROM usuario WHERE nombre = ?', ('operador',))
        # fetchone devuelve una fila o None cuando no hay coincidencias.
        fila = cursor.fetchone()
        # Si no se encontró una fila, actuamos según la finalidad de esta función.
        if fila is None:
            print('Configuración inicial. Ingrese contraseña para el usuario "operador"')
            # La contraseña se solicita al usuario: no queda escrita en el código fuente.
            clave = getpass('Cree una contraseña (mínimo 8 caracteres): ')
            # Exigimos una longitud mínima y rechazamos claves compuestas solo por espacios.
            # bcrypt admite como máximo 72 bytes; UTF-8 puede usar varios bytes por carácter.
            if len(clave) < 8 or clave.strip() == '' or len(clave.encode('utf-8')) > 72:
                print('Contraseña inválida: mínimo 8 caracteres y máximo 72 bytes.')
                return False
            # Confirmamos la contraseña para evitar registrar un error de digitación.
            if clave != getpass('Repita la contraseña: '):
                print('Las contraseñas no coinciden.')
                return False
            # bcrypt genera un hash con salt. No guardamos la contraseña original.
            # encode transforma el texto a bytes y gensalt genera un salt aleatorio.
            # El salt queda incorporado en el hash y dificulta ataques con tablas precalculadas.
            hash_clave = bcrypt.hashpw(clave.encode('utf-8'), bcrypt.gensalt())
            # Insertamos el nombre y el hash, nunca la contraseña original.
            cursor.execute('INSERT INTO usuario VALUES (?, ?)', ('operador', hash_clave))
            print("Contraseña creada.")
        # commit confirma los cambios pendientes; sin él no se garantiza su persistencia.
        conexion.commit()
        return True
    # Capturamos los errores de SQLite sin exponer detalles internos al usuario.
    except sqlite3.Error:
        print('No fue posible preparar la base de datos.')
        return False
    # finally se ejecuta tanto en éxito como en error, incluso si hubo return.
    finally:
        # Se cierra incluso si ocurre un error o se ejecuta return.
        # Solo cerramos la conexión si efectivamente se abrió.
        if conexion is not None:
            conexion.close()


# 2. AUTENTICACIÓN
# Recibe las credenciales ingresadas y retorna True únicamente si coinciden
# con el usuario y el hash almacenado. Nunca compara contraseñas en texto plano.
def autenticar(usuario, clave):
    # Validamos las credenciales antes de acceder a SQLite.
    # No eliminamos espacios de la contraseña: modificaríamos el secreto ingresado.
    if usuario != 'operador' or clave.strip() == '' or len(clave.encode('utf-8')) > 72:
        return False
    # Inicializamos la conexión antes de try para saber si llegó a abrirse.
    conexion = None
    try:
        # Abre la base SQLite; si el archivo no existe, SQLite lo crea.
        conexion = sqlite3.connect(BD)
        # El cursor permite enviar instrucciones SQL y recuperar sus resultados.
        cursor = conexion.cursor()
        # Los parámetros separan los datos de las instrucciones SQL.
        cursor.execute('SELECT hash FROM usuario WHERE nombre = ?', (usuario,))
        # fetchone devuelve una fila o None cuando no hay coincidencias.
        fila = cursor.fetchone()
        # Si no se encontró una fila, actuamos según la finalidad de esta función.
        if fila is None:
            return False
        # checkpw verifica la clave contra el hash almacenado, utilizando su salt original.
        # No se genera un hash nuevo con un salt diferente para comparar directamente.
        return bcrypt.checkpw(clave.encode('utf-8'), fila[0])
    # Un fallo de base de datos o un hash inválido nunca debe conceder acceso.
    except (sqlite3.Error, ValueError):
        print('No fue posible verificar las credenciales.')
        return False
    # finally se ejecuta tanto en éxito como en error, incluso si hubo return.
    finally:
        # Solo cerramos la conexión si efectivamente se abrió.
        if conexion is not None:
            conexion.close()


# 3. VALIDACIÓN DE LOS DATOS EXTERNOS
# Una respuesta HTTP exitosa no garantiza que los datos sean correctos.
# Retorna una tupla (fecha, valor) o genera ValueError si los datos son inválidos.
def validar_respuesta(datos, indicador):
    # El JSON debe representar un diccionario que contenga el indicador solicitado.
    if not isinstance(datos, dict) or indicador not in datos:
        raise ValueError('Falta el indicador.')
    # Extraemos exclusivamente los datos del indicador seleccionado.
    registro = datos[indicador]
    # Comprobamos que el registro interno también tenga la estructura esperada.
    if not isinstance(registro, dict):
        raise ValueError('Registro inválido.')
    # UF usa fecha diaria; UTM utiliza un período mensual. No inventamos un día.
    if indicador == 'uf':
        fecha = registro.get('fecha')
        formato = '%Y-%m-%d'
        largo = 10
    else:
        fecha = registro.get('mes')
        formato = '%Y-%m'
        largo = 7
    # get devuelve None si falta el campo, permitiendo rechazarlo de manera controlada.
    valor = registro.get('valor')
    # Comprobamos el tipo de dato y la longitud del formato antes de convertirlo.
    if not isinstance(fecha, str) or len(fecha) != largo:
        raise ValueError('Período inválido.')
    # strptime verifica que la fecha exista; strftime comprueba el formato exacto.
    # strptime genera ValueError si la fecha o el mes no existen.
    periodo = datetime.strptime(fecha, formato)
    # Rechazamos formatos distintos del esperado y períodos futuros.
    if periodo.strftime(formato) != fecha or periodo.date() > date.today():
        raise ValueError('Período inválido.')
    # type excluye los booleanos, aunque Python los relaciona con los enteros.
    if type(valor) != int and type(valor) != float:
        raise ValueError('Valor no numérico.')
    # Un indicador debe ser positivo y finito. El límite superior es una regla
    # preventiva de este ejemplo, no un máximo oficial de la UF o la UTM.
    if valor <= 0 or valor > 1e12 or not math.isfinite(valor):
        raise ValueError('Valor inválido.')
    # Python empaqueta ambos valores en una tupla para devolverlos al programa principal.
    return fecha, valor


# 4. CONSUMO DE LA API
# Solicita los indicadores mediante HTTPS, interpreta el JSON y valida el dato.
# Retorna la tupla validada o None si ocurre un fallo recuperable.
def consultar(indicador):
    # Lista cerrada de indicadores permitidos: no aceptamos valores arbitrarios.
    if indicador != 'uf' and indicador != 'utm':
        print('Indicador inválido.')
        # None indica que no existe un resultado válido para mostrar o guardar.
        return None
    try:
        # timeout evita una espera indefinida ante un servicio que no responde.
        respuesta = requests.get(API, timeout=5)
        # Genera HTTPError si el servidor devuelve un estado HTTP de error (4xx o 5xx).
        respuesta.raise_for_status()
        # Deserializa el JSON en estructuras de Python; puede fallar si el contenido es inválido.
        datos = respuesta.json()
        # Antes de mostrar o guardar el dato, comprobamos su estructura y contenido.
        return validar_respuesta(datos, indicador)
    # Las excepciones específicas se capturan antes de RequestException, su clase general.
    except requests.exceptions.Timeout:
        print('El servicio tardó demasiado en responder.')
    # Controla problemas de conectividad, por ejemplo una red no disponible.
    except requests.exceptions.ConnectionError:
        print('No fue posible conectar con el servicio.')
    # Distingue un error informado por el servidor de una falla de conexión.
    except requests.exceptions.HTTPError:
        print('El servicio devolvió un error HTTP.')
    # El servidor podría devolver HTML u otro contenido en lugar de JSON.
    except requests.exceptions.JSONDecodeError:
        print('El servicio no devolvió JSON válido.')
    # Captura otros errores de requests sin imprimir URLs ni detalles sensibles.
    except requests.exceptions.RequestException:
        print('No fue posible completar la solicitud.')
    # Controla los datos que no cumplen las reglas de validar_respuesta.
    except ValueError:
        print('Los datos recibidos no son válidos.')
    # None indica que no existe un resultado válido para mostrar o guardar.
    return None


# 5. PERSISTENCIA DE CONSULTAS
# Guarda solamente el resultado validado que el usuario autorizó almacenar.
# Retorna True si se confirmó el INSERT o False si no pudo realizarse.
def guardar(usuario, indicador, fecha, valor):
    # Inicializamos la conexión antes de try para saber si llegó a abrirse.
    conexion = None
    try:
        # Abre la base SQLite; si el archivo no existe, SQLite lo crea.
        conexion = sqlite3.connect(BD)
        # El cursor permite enviar instrucciones SQL y recuperar sus resultados.
        cursor = conexion.cursor()
        # Registramos la hora local al guardar, distinta del período informado por la API.
        fecha_consulta = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        # Enumeramos las columnas y usamos un marcador ? por cada dato.
        # SQLite asignará automáticamente el identificador entero del registro.
        sql = '''INSERT INTO consulta
            (usuario, indicador, fecha_valor, valor, fecha_consulta, fuente)
            VALUES (?, ?, ?, ?, ?, ?)'''
        # Entregamos los valores mediante una tupla; no concatenamos SQL con datos externos.
        cursor.execute(sql, (usuario, indicador, fecha, valor, fecha_consulta, API))
        # commit confirma los cambios pendientes; sin él no se garantiza su persistencia.
        conexion.commit()
        return True
    # Capturamos los errores de SQLite sin exponer detalles internos al usuario.
    except sqlite3.Error:
        print('No fue posible guardar la consulta.')
        return False
    # finally se ejecuta tanto en éxito como en error, incluso si hubo return.
    finally:
        # Solo cerramos la conexión si efectivamente se abrió.
        if conexion is not None:
            conexion.close()


# 6. CONSULTA DEL HISTORIAL
# Recupera y muestra los registros del usuario autenticado, del más reciente al más antiguo.
def historial(usuario):
    # Inicializamos la conexión antes de try para saber si llegó a abrirse.
    conexion = None
    try:
        # Abre la base SQLite; si el archivo no existe, SQLite lo crea.
        conexion = sqlite3.connect(BD)
        # El cursor permite enviar instrucciones SQL y recuperar sus resultados.
        cursor = conexion.cursor()
        # Cada usuario solo puede consultar sus propios registros.
        cursor.execute('''SELECT indicador, fecha_valor, valor, fecha_consulta, fuente
            FROM consulta WHERE usuario = ? ORDER BY id DESC''', (usuario,))
        # fetchall recupera todas las filas obtenidas por SELECT como una lista.
        filas = cursor.fetchall()
        # Un historial vacío es una situación normal, no un error de SQLite.
        if len(filas) == 0:
            print('No hay consultas guardadas.')
        # Recorremos las filas y mostramos sus columnas en el orden definido por SELECT.
        for fila in filas:
            print(f'{fila[0].upper()} | {fila[1]} | ${fila[2]:,.2f} CLP | {fila[3]} | {fila[4]}')
    # Capturamos los errores de SQLite sin exponer detalles internos al usuario.
    except sqlite3.Error:
        print('No fue posible consultar el historial.')
    # finally se ejecuta tanto en éxito como en error, incluso si hubo return.
    finally:
        # Solo cerramos la conexión si efectivamente se abrió.
        if conexion is not None:
            conexion.close()


# 7. PROGRAMA PRINCIPAL
# Coordina la preparación, autenticación y ejecución del menú.
# Las funciones anteriores separan responsabilidades sin introducir clases innecesarias.
def main():
    # No permitimos iniciar sesión si la preparación de la base falla.
    if not preparar_bd():
        return
    # Contador y bandera para controlar el acceso sin utilizar ciclos infinitos.
    intentos = 0
    acceso = False
    # El ciclo termina al autenticar correctamente o al alcanzar tres intentos.
    while intentos < 3 and not acceso:
        # strip elimina espacios exteriores del nombre, no de la contraseña.
        print('\nBienvenido, por favor identífiquese.')
        usuario = input('Usuario: ').strip()
        clave = getpass('Contraseña: ')
        # La función retorna un booleano que controla la continuidad del ciclo.
        acceso = autenticar(usuario, clave)
        # Contabilizamos cada intento, independientemente de su resultado.
        intentos = intentos + 1
        # Un mensaje genérico evita distinguir públicamente usuario inexistente y clave incorrecta.
        if not acceso:
            print('Usuario o contraseña incorrectos.')
    # Un mensaje genérico evita distinguir públicamente usuario inexistente y clave incorrecta.
    if not acceso:
        print('Acceso denegado.')
        return
    # Valor inicial que permite ingresar al menú por primera vez.
    opcion = ''
    # El menú se repite hasta que el usuario selecciona explícitamente Salir.
    while opcion != '0':
        print('\n1. Consultar UF\n2. Consultar UTM\n3. Ver historial\n0. Salir')
        opcion = input('Opción: ').strip()
        # Solo las opciones permitidas llegan a la función que consume la API.
        if opcion == '1' or opcion == '2':
            if opcion == '1':
                indicador = 'uf'
            else:
                indicador = 'utm'
            # Ejecutamos la consulta; si falla, la función retorna None y el menú continúa.
            resultado = consultar(indicador)
            # Solo se ofrece guardar cuando contamos con un resultado válido.
            if resultado is not None:
                # Desempaquetamos los dos componentes de la tupla retornada.
                fecha, valor = resultado
                print(f'{indicador.upper()}: ${valor:,.2f} CLP | Período: {fecha}')
                # Normalizamos la respuesta para aceptar s/S y n/N sin guardar por defecto.
                decision = input('¿Guardar consulta? (s/n): ').strip().lower()
                # El almacenamiento exige consentimiento explícito del usuario.
                if decision == 's':
                    if guardar(usuario, indicador, fecha, valor):
                        print('Consulta guardada.')
                # Una respuesta distinta de s o n es inválida y tampoco autoriza el INSERT.
                elif decision != 'n':
                    print('Opción inválida. No se guardó la consulta.')
        # El historial recibe el nombre del usuario que ya fue autenticado.
        elif opcion == '3':
            historial(usuario)
        # Cualquier otra opción se rechaza sin cerrar el programa.
        elif opcion != '0':
            print('Opción inválida.')
    print('Programa finalizado.')


# REVISIÓN TÉCNICA CON IA (ejemplo docente, herramienta: ChatGPT).
# Decisión: modificar la solución anterior que utilizaba contextlib.closing.
# Fundamento: usar connect, cursor, commit y finally, ya estudiados en clases.
# Se conserva el cierre de conexiones incluso ante excepciones.
# Se conserva bcrypt para proteger las contraseñas y getpass para ocultarlas.
# Se conserva timeout=5 para limitar la espera de la solicitud.
# Se mantienen las consultas parametrizadas para separar SQL y datos.
# Cada estudiante debe documentar sus propias pruebas y decisiones reales.

# Este bloque ejecuta main únicamente al iniciar este archivo directamente.
# Si se importa para realizar pruebas, el menú no se inicia automáticamente.
if __name__ == '__main__':
    try:
        main()
    # Ctrl+C o el fin de la entrada permiten terminar sin mostrar un traceback.
    except (KeyboardInterrupt, EOFError):
        print('\nPrograma finalizado.')

