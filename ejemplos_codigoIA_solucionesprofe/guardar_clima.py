from conexion import conectar


def guardar_clima(ciudad, temperatura_c, estado_tiempo, humedad):
    conexion = conectar()

    try:
        cursor = conexion.execute("""
            INSERT INTO consultas_clima
                (ciudad, temperatura_c, estado_tiempo, humedad)
            VALUES (?, ?, ?, ?)
        """, (ciudad, temperatura_c, estado_tiempo, humedad))

        conexion.commit()
        return cursor.lastrowid
    finally:
        conexion.close()


if __name__ == "__main__":
    id_guardado = guardar_clima("Temuco", 16.5, "Nublado", 82)

    conexion = conectar()
    try:
        fila = conexion.execute("""
            SELECT id, ciudad, temperatura_c, estado_tiempo, humedad
            FROM consultas_clima
            WHERE id = ?
        """, (id_guardado,)).fetchone()

        print("Registro leído desde SQLite:", fila)
    finally:
        conexion.close()