import sqlite3
import datetime
import flet as ft

DB_FILE = "ganaderia.db"

# ----------------------
# Base de datos (SQLite)
# ----------------------

def conectar():
    return sqlite3.connect(DB_FILE)


def crear_tablas():
    conn = conectar()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS vacas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        estado TEXT NOT NULL,
        fecha_nacimiento TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS produccion_leche (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vaca_id INTEGER,
        fecha TEXT,
        litros REAL,
        FOREIGN KEY(vaca_id) REFERENCES vacas(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS alimentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        cantidad REAL,
        unidad TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS movimientos_alimentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        alimento_id INTEGER,
        tipo TEXT,
        cantidad REAL,
        fecha TEXT,
        notas TEXT,
        FOREIGN KEY(alimento_id) REFERENCES alimentos(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS medicamentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vaca_id INTEGER,
        nombre TEXT,
        fecha TEXT,
        precio REAL,
        notas TEXT,
        FOREIGN KEY(vaca_id) REFERENCES vacas(id)
    )
    """)

    conn.commit()
    conn.close()


# ----------------------
# Operaciones DB simples
# ----------------------

def crear_usuario(username, password):
    conn = conectar()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO usuarios (username, password) VALUES (?,?)", (username, password))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def autenticar(username, password):
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT id FROM usuarios WHERE username=? AND password=?", (username, password))
    row = c.fetchone()
    conn.close()
    return row is not None


# Vaca
def agregar_vaca(nombre, estado, fecha_nac):
    conn = conectar()
    c = conn.cursor()
    c.execute("INSERT INTO vacas (nombre, estado, fecha_nacimiento) VALUES (?,?,?)", (nombre, estado, fecha_nac))
    conn.commit()
    conn.close()


def listar_vacas():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT id, nombre, estado, fecha_nacimiento FROM vacas ORDER BY id")
    rows = c.fetchall()
    conn.close()
    return rows


# Produccion
def registrar_produccion(vaca_id, fecha, litros):
    conn = conectar()
    c = conn.cursor()
    c.execute("INSERT INTO produccion_leche (vaca_id, fecha, litros) VALUES (?,?,?)", (vaca_id, fecha, litros))
    conn.commit()
    conn.close()


def listar_produccion():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT p.id, v.nombre, p.fecha, p.litros FROM produccion_leche p JOIN vacas v ON p.vaca_id=v.id ORDER BY p.fecha DESC")
    rows = c.fetchall()
    conn.close()
    return rows


def produccion_total_desde_hasta(fecha_ini, fecha_fin):
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT SUM(litros) FROM produccion_leche WHERE fecha BETWEEN ? AND ?", (fecha_ini, fecha_fin))
    total = c.fetchone()[0] or 0
    conn.close()
    return total


# Alimentos
def agregar_alimento(nombre, cantidad, unidad):
    conn = conectar()
    c = conn.cursor()
    c.execute("INSERT INTO alimentos (nombre, cantidad, unidad) VALUES (?,?,?)", (nombre, cantidad, unidad))
    conn.commit()
    conn.close()


def listar_alimentos():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT id, nombre, cantidad, unidad FROM alimentos ORDER BY id")
    rows = c.fetchall()
    conn.close()
    return rows


def movimiento_alimento(alimento_id, tipo, cantidad, notas):
    conn = conectar()
    c = conn.cursor()
    fecha = str(datetime.date.today())
    c.execute("INSERT INTO movimientos_alimentos (alimento_id, tipo, cantidad, fecha, notas) VALUES (?,?,?,?,?)",
              (alimento_id, tipo, cantidad, fecha, notas))
    # actualizar stock
    if tipo == "salida":
        c.execute("UPDATE alimentos SET cantidad = cantidad - ? WHERE id=?", (cantidad, alimento_id))
    else:
        c.execute("UPDATE alimentos SET cantidad = cantidad + ? WHERE id=?", (cantidad, alimento_id))
    conn.commit()
    conn.close()


# Medicamentos
def registrar_medicamento(vaca_id, nombre, fecha, precio, notas):
    conn = conectar()
    c = conn.cursor()
    c.execute("INSERT INTO medicamentos (vaca_id, nombre, fecha, precio, notas) VALUES (?,?,?,?,?)", (vaca_id, nombre, fecha, precio, notas))
    conn.commit()
    conn.close()


def listar_medicamentos():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT m.id, v.nombre, m.nombre, m.fecha, m.precio FROM medicamentos m JOIN vacas v ON m.vaca_id=v.id ORDER BY m.fecha DESC")
    rows = c.fetchall()
    conn.close()
    return rows


# ----------------------
# Interfaz con Flet
# ----------------------

def main(page: ft.Page):
    page.title = "CoMi Farm - Producción de Leche"
    page.window_width = 1000
    page.window_height = 700

    crear_tablas()

    # estado de sesión
    current_user = {"logged": False, "username": None}

    # --- Vistas ---
    # login view
    username = ft.TextField(label="Usuario")
    password = ft.TextField(label="Contraseña", password=True, can_reveal_password=True)
    login_msg = ft.Text("", color="red")

    def on_login(e):
        if autenticar(username.value, password.value):
            current_user["logged"] = True
            current_user["username"] = username.value
            page.snack_bar = ft.SnackBar(ft.Text(f"Bienvenido a CoMi Farm, {username.value}"))
            page.snack_bar.open = True
            page.update()
            page.views.append(main_view)
            page.go('/main')
        else:
            login_msg.value = "Usuario o contraseña incorrectos"
            page.update()

    def on_register(e):
        if username.value and password.value:
            ok = crear_usuario(username.value, password.value)
            if ok:
                login_msg.value = "Usuario creado. Inicia sesión."
            else:
                login_msg.value = "Usuario ya existe."
            page.update()

    login_view = ft.View('/login', controls=[
        ft.Column([
            ft.Text("Iniciar sesión en CoMi Farm", size=24),
            username,
            password,
            ft.Row([ft.ElevatedButton("Entrar", on_click=on_login), ft.ElevatedButton("Registrar", on_click=on_register)]),
            login_msg
        ], tight=True, alignment=ft.MainAxisAlignment.CENTER)
    ])

    # main view
    # components
    vaca_nombre = ft.TextField(label="Nombre de la vaca")
    vaca_estado = ft.Dropdown(width=200, label="Estado", options=[
        ft.dropdown.Option("ordeño"), ft.dropdown.Option("gestante"), ft.dropdown.Option("seca"), ft.dropdown.Option("muerta")
    ])
    vaca_fn = ft.TextField(label="Fecha Nac (YYYY-MM-DD)")

    produccion_vaca = ft.Dropdown(width=300, label="Vaca (para produccion)")
    litros_field = ft.TextField(label="Litros")

    alimento_nombre = ft.TextField(label="Nombre Insumo")
    alimento_cantidad = ft.TextField(label="Cantidad")
    alimento_unidad = ft.TextField(label="Unidad")

    medicamento_vaca = ft.Dropdown(width=300, label="Vaca (para medicamento)")
    medicamento_nombre = ft.TextField(label="Nombre Medicamento")
    medicamento_precio = ft.TextField(label="Precio")

    list_produccion = ft.ListView(expand=True, spacing=10)
    list_vacas = ft.ListView(expand=True, spacing=10)
    list_alimentos = ft.ListView(expand=True, spacing=10)
    list_medicamentos = ft.ListView(expand=True, spacing=10)

    # helper: actualizar dropdowns y listas
    def refresh_vacas():
        vacas = listar_vacas()
        produccion_vaca.options.clear()
        medicamento_vaca.options.clear()
        list_vacas.controls.clear()
        for v in vacas:
            produccion_vaca.options.append(ft.dropdown.Option(value=str(v[0]), text=f"{v[1]} (id:{v[0]})"))
            medicamento_vaca.options.append(ft.dropdown.Option(value=str(v[0]), text=f"{v[1]} (id:{v[0]})"))
            list_vacas.controls.append(ft.Card(ft.ListTile(title=ft.Text(f"{v[1]}"), subtitle=ft.Text(f"Estado: {v[2]} - Nac: {v[3]}"))))
        page.update()

    def refresh_produccion():
        rows = listar_produccion()
        list_produccion.controls.clear()
        for r in rows:
            list_produccion.controls.append(ft.ListTile(title=ft.Text(f"{r[1]} - {r[2]}"), subtitle=ft.Text(f"{r[3]} litros")))
        page.update()

    def refresh_alimentos():
        rows = listar_alimentos()
        list_alimentos.controls.clear()
        for r in rows:
            list_alimentos.controls.append(ft.ListTile(title=ft.Text(f"{r[1]}"), subtitle=ft.Text(f"{r[2]} {r[3]}")))
        page.update()

    def refresh_medicamentos():
        rows = listar_medicamentos()
        list_medicamentos.controls.clear()
        for r in rows:
            list_medicamentos.controls.append(ft.ListTile(title=ft.Text(f"{r[1]} - {r[2]}"), subtitle=ft.Text(f"{r[3]} - ${r[4]}")))
        page.update()

    # acciones
    def on_add_vaca(e):
        if vaca_nombre.value:
            agregar_vaca(vaca_nombre.value, vaca_estado.value or "ordeño", vaca_fn.value or "")
            vaca_nombre.value = ""
            vaca_fn.value = ""
            refresh_vacas()

    def on_registrar_produccion(e):
        if produccion_vaca.value and litros_field.value:
            try:
                litros = float(litros_field.value)
            except:
                page.snack_bar = ft.SnackBar(ft.Text("Litros inválidos"))
                page.snack_bar.open = True
                page.update()
                return
            registrar_produccion(int(produccion_vaca.value), str(datetime.date.today()), litros)
            litros_field.value = ""
            refresh_produccion()

    def on_add_alimento(e):
        if alimento_nombre.value and alimento_cantidad.value:
            try:
                cantidad = float(alimento_cantidad.value)
            except:
                page.snack_bar = ft.SnackBar(ft.Text("Cantidad inválida"))
                page.snack_bar.open = True
                page.update()
                return
            agregar_alimento(alimento_nombre.value, cantidad, alimento_unidad.value or "kg")
            alimento_nombre.value = ""
            alimento_cantidad.value = ""
            alimento_unidad.value = ""
            refresh_alimentos()

    def on_registrar_mov_alimento(e):
        if not list_alimentos.controls:
            page.snack_bar = ft.SnackBar(ft.Text("No hay insumos registrados"))
            page.snack_bar.open = True
            page.update()
            return
        rows = listar_alimentos()
        alimento_id = rows[0][0]
        movimiento_alimento(alimento_id, "salida", 1.0, "Uso diario")
        refresh_alimentos()

    def on_registrar_medicamento(e):
        if medicamento_vaca.value and medicamento_nombre.value and medicamento_precio.value:
            try:
                precio = float(medicamento_precio.value)
            except:
                page.snack_bar = ft.SnackBar(ft.Text("Precio inválido"))
                page.snack_bar.open = True
                page.update()
                return
            registrar_medicamento(int(medicamento_vaca.value), medicamento_nombre.value, str(datetime.date.today()), precio, "")
            medicamento_nombre.value = ""
            medicamento_precio.value = ""
            refresh_medicamentos()

    # Reportes simples
    fecha_ini = ft.TextField(label="Fecha inicio (YYYY-MM-DD)")
    fecha_fin = ft.TextField(label="Fecha fin (YYYY-MM-DD)")
    reporte_text = ft.Text()

    def on_generar_reporte(e):
        ini = fecha_ini.value or str(datetime.date.today())
        fin = fecha_fin.value or str(datetime.date.today())
        total = produccion_total_desde_hasta(ini, fin)
        reporte_text.value = f"Producción total entre {ini} y {fin}: {total} litros"
        page.update()

    # Layout main
    main_view = ft.View('/main', controls=[
        ft.AppBar(title=ft.Text("CoMi Farm")),
        ft.Row([
            ft.Column([
                ft.Text("Vacas", weight=ft.FontWeight.BOLD),
                vaca_nombre,
                vaca_estado,
                vaca_fn,
                ft.ElevatedButton("Agregar Vaca", on_click=on_add_vaca),
                ft.Divider(height=10),

                ft.Text("Registrar Producción", weight=ft.FontWeight.BOLD),
                produccion_vaca,
                litros_field,
                ft.ElevatedButton("Registrar Producción", on_click=on_registrar_produccion),
                ft.Divider(height=10),

                ft.Text("Alimentos", weight=ft.FontWeight.BOLD),
                alimento_nombre,
                alimento_cantidad,
                alimento_unidad,
                ft.ElevatedButton("Agregar Insumo", on_click=on_add_alimento),
                ft.ElevatedButton("Registrar Salida Insumo(Quick)", on_click=on_registrar_mov_alimento),
                ft.Divider(height=10),

                ft.Text("Medicamentos", weight=ft.FontWeight.BOLD),
                medicamento_vaca,
                medicamento_nombre,
                medicamento_precio,
                ft.ElevatedButton("Registrar Medicamento", on_click=on_registrar_medicamento),

            ], width=360, scroll=ft.ScrollMode.AUTO),

            ft.Column([
                ft.Text("Listado Vacas", weight=ft.FontWeight.BOLD),
                ft.Container(list_vacas, expand=True, padding=10, bgcolor=ft.colors.WHITE),
                ft.Divider(),
                ft.Text("Producción (historial)", weight=ft.FontWeight.BOLD),
                ft.Container(list_produccion, expand=True, padding=10, bgcolor=ft.colors.WHITE),
                ft.Divider(),
                ft.Text("Insumos", weight=ft.FontWeight.BOLD),
                ft.Container(list_alimentos, height=120, padding=10, bgcolor=ft.colors.WHITE),
                ft.Divider(),
                ft.Text("Medicamentos", weight=ft.FontWeight.BOLD),
                ft.Container(list_medicamentos, height=120, padding=10, bgcolor=ft.colors.WHITE),

                ft.Divider(),
                ft.Text("Reportes simples", weight=ft.FontWeight.BOLD),
                fecha_ini,
                fecha_fin,
                ft.ElevatedButton("Generar reporte", on_click=on_generar_reporte),
                reporte_text,

            ], expand=True)
        ])
    ])

    page.on_route_change = lambda route: None
    page.views.append(login_view)
    page.go('/login')

    refresh_vacas()
    refresh_produccion()
    refresh_alimentos()
    refresh_medicamentos()


if __name__ == '__main__':
    ft.app(target=main)