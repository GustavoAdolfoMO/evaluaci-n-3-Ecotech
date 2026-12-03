"""Login de consola con usuarios persistidos en SQLite y roles básicos."""

import getpass
import sqlite3
from contextlib import closing

import bcrypt

from datos.conexion import conectar


ROL_ADMIN = "admin"
ROL_USUARIO = "usuario"


def preparar_base_datos():
    """Crea la tabla si aún no existe; no borra las tablas del proyecto."""
    with closing(conectar()) as conexion:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                -- COLLATE NOCASE hace que "Eva" y "eva" sean el mismo usuario.
                usuario TEXT NOT NULL COLLATE NOCASE UNIQUE,
                -- BLOB guarda los bytes del hash bcrypt, nunca la contraseña original.
                password_hash BLOB NOT NULL,
                -- La base también rechaza roles que no estén permitidos.
                rol TEXT NOT NULL CHECK (rol IN ('admin', 'usuario'))
            )
        """)
        conexion.commit()


def _crear_usuario(usuario, contraseña, rol):
    """Función interna para crear cuentas con el rol indicado."""
    usuario = usuario.strip()
    contraseña_bytes = contraseña.encode("utf-8")

    # bcrypt admite como máximo 72 bytes. Se valida antes para evitar errores.
    if not usuario:
        raise ValueError("El nombre de usuario no puede estar vacío.")
    if not contraseña_bytes:
        raise ValueError("La contraseña no puede estar vacía.")
    if len(contraseña_bytes) > 72:
        raise ValueError("La contraseña no puede superar los 72 bytes.")
    if rol not in (ROL_ADMIN, ROL_USUARIO):
        raise ValueError("El rol indicado no es válido.")

    # gensalt crea una sal aleatoria; el hash resultante se guarda en vez de la clave.
    password_hash = bcrypt.hashpw(contraseña_bytes, bcrypt.gensalt())

    with closing(conectar()) as conexion:
        try:
            # Los signos ? son parámetros: los datos del usuario no se insertan
            # directamente dentro del texto SQL.
            conexion.execute(
                """
                INSERT INTO usuarios (usuario, password_hash, rol)
                VALUES (?, ?, ?)
                """,
                (usuario, password_hash, rol),
            )
            conexion.commit()
            return True
        except sqlite3.IntegrityError as error:
            conexion.rollback()
            if "UNIQUE constraint failed: usuarios.usuario" in str(error):
                return False
            # No ocultar otros errores de integridad que podrían indicar un problema.
            raise


def crear_usuario(usuario, contraseña):
    """Registra una cuenta normal; el formulario público no puede elegir el rol."""
    return _crear_usuario(usuario, contraseña, ROL_USUARIO)


def buscar_usuario(usuario):
    """Devuelve (id, nombre, hash, rol) o None si no existe."""
    with closing(conectar()) as conexion:
        return conexion.execute(
            "SELECT id, usuario, password_hash, rol FROM usuarios WHERE usuario = ?",
            (usuario.strip(),),
        ).fetchone()


def requerir_administrador(conexion, administrador_id):
    """Detiene la operación si el usuario de la sesión no es administrador."""
    registro = conexion.execute(
        "SELECT rol FROM usuarios WHERE id = ?", (administrador_id,)
    ).fetchone()
    if registro is None or registro[0] != ROL_ADMIN:
        raise PermissionError("Se requieren permisos de administrador.")


def listar_usuarios(administrador_id):
    """Lista solo datos públicos y comprueba los permisos antes de consultar."""
    with closing(conectar()) as conexion:
        requerir_administrador(conexion, administrador_id)
        return conexion.execute(
            "SELECT id, usuario, rol FROM usuarios ORDER BY usuario"
        ).fetchall()


def autenticar(usuario, contraseña):
    """Comprueba la clave contra el hash; devuelve (id, nombre, rol) al validar."""
    registro = buscar_usuario(usuario)
    if registro is None:
        return None

    usuario_id, nombre, password_hash, rol = registro
    contraseña_bytes = contraseña.encode("utf-8")
    # checkpw compara la clave ingresada con el hash sin recuperar la clave guardada.
    if len(contraseña_bytes) <= 72 and bcrypt.checkpw(
        contraseña_bytes, password_hash
    ):
        return usuario_id, nombre, rol
    return None


def actualizar_usuario(
    administrador_id, usuario_id, nuevo_usuario=None, nueva_contraseña=None
):
    """Cambia nombre y/o contraseña; None significa "dejar ese dato igual"."""
    campos = []
    valores = []

    if nuevo_usuario is not None:
        nuevo_usuario = nuevo_usuario.strip()
        if not nuevo_usuario:
            raise ValueError("El nombre de usuario no puede estar vacío.")
        campos.append("usuario = ?")
        valores.append(nuevo_usuario)

    if nueva_contraseña is not None:
        contraseña_bytes = nueva_contraseña.encode("utf-8")
        if not contraseña_bytes:
            raise ValueError("La contraseña no puede estar vacía.")
        if len(contraseña_bytes) > 72:
            raise ValueError("La contraseña no puede superar los 72 bytes.")
        # La contraseña nueva también se almacena como hash, no como texto.
        campos.append("password_hash = ?")
        valores.append(bcrypt.hashpw(contraseña_bytes, bcrypt.gensalt()))

    if not campos:
        return False

    valores.append(usuario_id)
    with closing(conectar()) as conexion:
        try:
            # Los nombres de columna vienen de este código; los valores usan ?.
            requerir_administrador(conexion, administrador_id)
            cursor = conexion.execute(
                f"UPDATE usuarios SET {', '.join(campos)} WHERE id = ?",
                valores,
            )
            conexion.commit()
            return cursor.rowcount > 0
        except sqlite3.IntegrityError as error:
            conexion.rollback()
            if "UNIQUE constraint failed: usuarios.usuario" in str(error):
                return False
            raise


def eliminar_usuario(usuario_id, administrador_id):
    """Elimina una cuenta, pero protege la sesión actual y al último admin."""
    with closing(conectar()) as conexion:
        requerir_administrador(conexion, administrador_id)
        if usuario_id == administrador_id:
            raise ValueError(
                "No puedes eliminar la cuenta con la que iniciaste sesión."
            )

        usuario = conexion.execute(
            "SELECT rol FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        if usuario is None:
            return False

        if usuario[0] == ROL_ADMIN:
            administradores = conexion.execute(
                "SELECT COUNT(*) FROM usuarios WHERE rol = ?",
                (ROL_ADMIN,),
            ).fetchone()[0]
            if administradores <= 1:
                raise ValueError("No se puede eliminar al último administrador.")

        conexion.execute("DELETE FROM usuarios WHERE id = ?", (usuario_id,))
        conexion.commit()
        return True


def configurar_administrador_inicial():
    """Si no hay administrador, solicita las credenciales para crear uno."""
    with closing(conectar()) as conexion:
        administradores = conexion.execute(
            "SELECT COUNT(*) FROM usuarios WHERE rol = ?",
            (ROL_ADMIN,),
        ).fetchone()[0]
    if administradores:
        return

    print("\nNo hay administrador. Configura la cuenta que gestionará los usuarios.")
    while True:
        usuario = input("Usuario administrador: ").strip()
        contraseña = getpass.getpass("Contraseña del administrador: ")
        confirmacion = getpass.getpass("Confirma la contraseña: ")

        if contraseña != confirmacion:
            print("Las contraseñas no coinciden. Intenta otra vez.")
            continue

        try:
            creado = _crear_usuario(usuario, contraseña, ROL_ADMIN)
        except ValueError as error:
            print(error)
            continue

        if creado:
            print("Administrador creado correctamente.")
            return
        print("Ese nombre de usuario ya existe. Intenta con otro.")


def iniciar_sesion():
    """Inicia sesión y abre el menú de administración solo para el rol admin."""
    usuario = input("Ingresa tu usuario: ")
    contraseña = getpass.getpass("Ingresa tu contraseña: ")
    sesion = autenticar(usuario, contraseña)

    if sesion is None:
        print("Usuario o contraseña incorrectos.")
        return

    print(f"Inicio de sesión exitoso. Hola, {sesion[1]}.")
    if sesion[2] == ROL_ADMIN:
        menu_administrador(sesion[0])


def menu_administrador(administrador_id):
    """Menú disponible tras autenticar una cuenta con permisos de administrador."""
    while True:
        print("\n--- Administración de usuarios ---")
        print("1. Listar usuarios")
        print("2. Editar usuario")
        print("3. Eliminar usuario")
        print("4. Cerrar sesión")
        opcion = input("Selecciona una opción: ")

        if opcion == "1":
            for usuario_id, nombre, rol in listar_usuarios(administrador_id):
                print(f"ID: {usuario_id} | Usuario: {nombre} | Rol: {rol}")
        elif opcion == "2":
            editar_usuario(administrador_id)
        elif opcion == "3":
            borrar_usuario(administrador_id)
        elif opcion == "4":
            return
        else:
            print("Opción no válida.")


def editar_usuario(administrador_id):
    """Pide los cambios; dejar un campo vacío conserva su valor actual."""
    nombre = input("Usuario que deseas editar: ").strip()
    registro = buscar_usuario(nombre)
    if registro is None:
        print("No se encontró ese usuario.")
        return

    nuevo_nombre = input(
        "Nuevo nombre (Enter para mantener el actual): "
    ).strip()
    nueva_contraseña = getpass.getpass(
        "Nueva contraseña (Enter para mantener la actual): "
    )

    try:
        actualizado = actualizar_usuario(
            administrador_id,
            registro[0],
            nuevo_usuario=nuevo_nombre or None,
            nueva_contraseña=nueva_contraseña or None,
        )
    except ValueError as error:
        print(error)
        return

    if actualizado:
        print("Usuario actualizado correctamente.")
    else:
        print("No se pudo actualizar: el nombre ya existe o no hubo cambios.")


def borrar_usuario(administrador_id):
    """Pide confirmación antes de eliminar una cuenta."""
    nombre = input("Usuario que deseas eliminar: ").strip()
    registro = buscar_usuario(nombre)
    if registro is None:
        print("No se encontró ese usuario.")
        return

    confirmacion = input(
        f"¿Seguro que deseas eliminar a {registro[1]}? (s/n): "
    ).strip().lower()
    if confirmacion != "s":
        print("Operación cancelada.")
        return

    try:
        eliminado = eliminar_usuario(registro[0], administrador_id)
    except ValueError as error:
        print(error)
        return

    if eliminado:
        print("Usuario eliminado correctamente.")


def main():
    """Prepara la base y ejecuta el menú principal hasta que se elija salir."""
    preparar_base_datos()
    configurar_administrador_inicial()

    while True:
        print("\n****** SISTEMA DE LOGIN ******")
        print("1. Registrar usuario")
        print("2. Iniciar sesión")
        print("3. Salir")
        opcion = input("Selecciona una opción: ")

        if opcion == "1":
            usuario = input("Crea tu usuario: ").strip()
            contraseña = getpass.getpass("Crea tu contraseña: ")
            try:
                creado = crear_usuario(usuario, contraseña)
            except ValueError as error:
                print(error)
                continue
            if creado:
                print("Usuario registrado correctamente.")
            else:
                print("Ese nombre de usuario ya está registrado.")
        elif opcion == "2":
            iniciar_sesion()
        elif opcion == "3":
            print("Hasta luego.")
            return
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    # Al importar este archivo desde otro módulo, no se inicia el menú por accidente.
    main()
