# main.py
import mysql.connector
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Gestión de productos")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # o ["*"] solo en dev
    allow_credentials=True,                   # si usas cookies/sesión
    allow_methods=["*"],                      # GET, POST, PUT, DELETE, OPTIONS
    allow_headers=["*"],                      # Content-Type, Authorization, etc.
)

class Producto(BaseModel):
    id: Optional[int] = None
    nombre: str
    precio: float
    disponible: bool = True
    descripcion: Optional[str] = None
# --------- Conexión a MySQL ---------

def get_conn():
    return mysql.connector.connect(
        host="localhost",
        user="root",           # tu usuario
        password="12345678",   # tu contraseña
        database="clases"      # tu base de datos
    )

# --------- ENDPOINTS ---------

# Listar todos
@app.get("/productos", response_model=List[Producto])
def listar_productos():
    conn = get_conn()
    cursor = conn.cursor(dictionary=True)

    sql = "SELECT id, nombre, precio, disponible, descripcion FROM productos"
    cursor.execute(sql)
    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    productos: List[Producto] = []
    for r in rows:
        producto = Producto(
            id=r["id"],
            nombre=r["nombre"],
            precio=float(r["precio"]),
            disponible=bool(r["disponible"]),
            descripcion=r["descripcion"],
        )
        productos.append(producto)

    return productos


# Crear 
@app.post("/productos")
def crear_producto(p: Producto):
    conn = get_conn()
    try:
        cur = conn.cursor()
        sql = "INSERT INTO productos (nombre, precio, disponible, descripcion) VALUES (%s, %s, %s, %s)"
        cur.execute(sql, (p.nombre, p.precio, int(p.disponible), p.descripcion))
        conn.commit()
        cur.close()
        conn.close()
        mensaje = {"mensaje": "Producto creado con éxito"}
        return mensaje
    except mysql.connector.Error as e:
        conn.rollback()
        conn.close()
        raise HTTPException(status_code=400, detail=f"Error al crear producto: {str(e)}")
    
# Eliminar  
@app.delete("/productos/{producto_id}")
def eliminar_producto(producto_id: int):
    conn = get_conn()
    cur = conn.cursor()

    sql = "DELETE FROM productos WHERE id = %s"
    cur.execute(sql, (producto_id,))
    conn.commit()
    cantidad_eliminados = cur.rowcount

    cur.close()
    conn.close()

    if cantidad_eliminados == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    mensaje = {"mensaje": "Producto eliminado con éxito"}
    return mensaje


# Obtener uno por ID
@app.get("/productos/{producto_id}", response_model=Producto)
def obtener_producto(producto_id: int):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    sql = "SELECT id, nombre, precio, disponible, descripcion FROM productos WHERE id = %s"
    cur.execute(sql, (producto_id,))
    r = cur.fetchone()
    cur.close()
    conn.close()

    if not r:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    producto = Producto(
        id=r["id"],
        nombre=r["nombre"],
        precio=float(r["precio"]),
        disponible=bool(r["disponible"]),
        descripcion=r["descripcion"],
    )
    return producto


# Actualizar  
@app.put("/productos/{producto_id}")
def actualizar_producto(producto_id: int, p: Producto):
    conn = get_conn()
    try:
        cur = conn.cursor()

        sql = """
            UPDATE productos
               SET nombre = %s,
                   precio = %s,
                   disponible = %s,
                   descripcion = %s
             WHERE id = %s
        """
        cur.execute(sql, (p.nombre, p.precio, int(p.disponible), p.descripcion, producto_id))

        conn.commit()

        cantidad_modificados = cur.rowcount
        cur.close()
        conn.close()
        
        if cantidad_modificados == 0:  
            raise HTTPException(status_code=404, detail="Producto no encontrado")

        mensaje = {"mensaje": "Producto actualizado con éxito"}
        return mensaje
    except mysql.connector.Error as e:
        conn.rollback()
        conn.close()
        raise HTTPException(status_code=400, detail=f"Error al actualizar producto: {str(e)}")
