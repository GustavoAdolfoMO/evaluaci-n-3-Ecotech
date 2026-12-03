import getpass

import bcrypt

usuarios = {}


def crear_hash():
    continuar = True
    hash_generado = b""
    while continuar:
        clave = getpass.getpass("Nueva contraseña: ")
        clave_bytes = clave.encode("utf-8")

        if not clave or len(clave_bytes) > 72:
            print("Ingresa una contraseña de entre 1 y 72 bytes.")
            continue

        confirmar = getpass.getpass("Repite la contraseña: ")
        if clave != confirmar:
            print("Las contraseñas deben coincidir.")
            continue

        hash_generado = bcrypt.hashpw(clave_bytes, bcrypt.gensalt())
        continuar = False

    return hash_generado


def crear_admin_si_falta():
    if "admin" not in usuarios:
        print(
            "Configura la contraseña del administrador. el usuario 'admin' tiene acceso completo al sistema."
        )
        usuarios["admin"] = {"hash": crear_hash(), "rol": "admin"}


def login():
    nombre = input("Usuario: ").strip()
    clave = getpass.getpass("Contraseña: ").encode("utf-8")
    cuenta = usuarios.get(nombre)

    if (
        cuenta is not None
        and len(clave) <= 72
        and bcrypt.checkpw(clave, cuenta["hash"])
    ):
        print(f"Bienvenido, {nombre}.")
        return nombre

    print("Usuario o contraseña incorrectos.")
    return None


def administrar_usuarios(sesion):
    cuenta = usuarios.get(sesion)
    if cuenta is None or cuenta["rol"] != "admin":
        print("Acceso exclusivo del administrador.")
        return

    continuar = True
    while continuar:
        print("\n--- Administración de usuarios ---")
        print("1. Agregar usuario")
        print("2. Editar usuario")
        print("3. Eliminar usuario")
        print("4. Cerrar sesión")
        opcion = input("Selecciona una opción: ").strip()

        if opcion == "4":
            continuar = False
            continue

        if opcion not in ("1", "2", "3"):
            print("Opción no válida.")
            continue

        nombre = input("Nombre del usuario que quieres administrar: ").strip()
        if not nombre:
            print("El nombre es obligatorio.")
            continue

        if opcion == "1":
            if nombre in usuarios:
                print("Ese nombre ya existe.")
                continue

            usuarios[nombre] = {"hash": crear_hash(), "rol": "usuario"}
            print("Usuario agregado.")
            continue

        if nombre not in usuarios:
            print("El usuario no existe.")
            continue

        if usuarios[nombre]["rol"] == "admin":
            print("La cuenta administradora está protegida.")
            continue

        if opcion == "2":
            nuevo_nombre = input("Nuevo nombre (Enter para conservar): ").strip()
            nuevo_nombre = nuevo_nombre or nombre

            if nuevo_nombre != nombre and nuevo_nombre in usuarios:
                print("Ese nombre ya existe.")
                continue

            usuario_editado = usuarios[nombre]
            cambiar = input("¿Cambiar también la contraseña? [s/N]: ").strip().lower()
            if cambiar == "s":
                usuario_editado["hash"] = crear_hash()

            if nuevo_nombre != nombre:
                usuarios[nuevo_nombre] = usuarios.pop(nombre)

            print("Edición finalizada.")

        elif opcion == "3":
            confirmar = input(f"¿Eliminar a {nombre}? Escribe SI: ").strip()
            if confirmar == "SI":
                del usuarios[nombre]
                print("Usuario eliminado.")
            else:
                print("Eliminación cancelada.")


def main():
    crear_admin_si_falta()

    continuar = True
    while continuar:
        print("\n--- EcoTech ---")
        print("1. Iniciar sesión")
        print("2. Salir")
        opcion = input("Selecciona una opción: ").strip()

        if opcion == "2":
            print("Hasta luego.")
            continuar = False
        elif opcion == "1":
            sesion = login()
            if sesion is None:
                continue

            if usuarios[sesion]["rol"] == "admin":
                administrar_usuarios(sesion)
            else:
                print("Menú de usuario de EcoTech.")
                input("Presiona Enter para cerrar sesión.")
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main()
