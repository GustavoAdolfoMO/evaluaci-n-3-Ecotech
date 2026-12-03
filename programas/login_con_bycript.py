import getpass

import bcrypt

usuarios = {}


def registrar():
    usuario = input("Crea tu usuario: ")
    Contraseña = getpass.getpass(
        "Crea tu contraseña: "
    )  # getpass = no muestra la contraseña mientras se escribe

    contraseña_a_bytes = Contraseña.encode("utf-8")
    salt = bcrypt.gensalt()  # genera una sal (por si dos usuarios tienen la misma contraseña, no se vea igual)
    contraseña_con_hash = bcrypt.hashpw(
        contraseña_a_bytes, salt
    )  # utiliza la sal para hashear la contraseña

    usuarios[usuario] = contraseña_con_hash

    print("Usuario registrado correctamente")


usuarios = {}


def login():
    usuario = input("Ingresa tu usuario: ")
    contraseña = getpass.getpass("Ingresa tu contraseña: ")

    if usuario in usuarios:
        contraseña_con_hash = usuarios[usuario]

        if bcrypt.checkpw(contraseña.encode("utf-8"), contraseña_con_hash):
            print("Inicio de sesión exitoso")
        else:
            print("Usuario o contraseña incorrectos")
    else:
        print("Usuario o contraseña incorrectos")


continuar = True

while continuar:
    print("******SISTEMA DE LOGIN TERRIBLE BKN ******")
    print("1. Registrar usuario")
    print("2. Iniciar sesión")
    print("3. Salir")

    opcion = input("Selecciona una opción: ")

    if opcion == "1":
        registrar()

    elif opcion == "2":
        login()

    elif opcion == "3":
        print("Hasta luego")
        continuar = False

    else:
        print("Opción no válida")
