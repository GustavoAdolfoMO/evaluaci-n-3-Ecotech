"""Registro de usuarios y acceso al menú de administración."""

import getpass

from login import (
    configurar_administrador_inicial,
    crear_usuario,
    iniciar_sesion,
    preparar_base_datos,
)


def guardar_usuario(usuario, contraseña):
    """Guarda un usuario normal usando la lógica compartida del proyecto.

    bcrypt.gensalt() genera una sal aleatoria que queda incluida en el hash
    almacenado. No hace falta guardar la sal en una columna aparte.
    """
    return crear_usuario(usuario, contraseña)


def registrar():
    """Pide los datos por consola e informa si se guardaron."""
    usuario = input("Crea tu usuario: ").strip()
    contraseña = getpass.getpass("Crea tu contraseña: ")

    try:
        guardado = guardar_usuario(usuario, contraseña)
    except ValueError as error:
        print(error)
        return

    if guardado:
        print("Usuario guardado correctamente.")
    else:
        print("Ese nombre de usuario ya está registrado.")


def main():
    preparar_base_datos()
    # Si todavía no hay admin, solicita crear uno al iniciar el programa.
    configurar_administrador_inicial()

    while True:
        print("\n--- Usuarios ---")
        print("1. Registrar usuario")
        print("2. Iniciar sesión")
        print("3. Salir")
        opcion = input("Selecciona una opción: ")

        if opcion == "1":
            registrar()
        elif opcion == "2":
            # Si inicia sesión un admin, se abre su menú para gestionar cuentas.
            iniciar_sesion()
        elif opcion == "3":
            print("Hasta luego.")
            return
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main()
