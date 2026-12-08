from datetime import datetime 
from flask import Flask, redirect, render_template, url_for 
from flask import request   
from models import Producto
import pandas as pd 
import plotly.express as px 
import plotly.io as pio

app = Flask(__name__)

# guarda los productos cargados desde el excel
lista_productos = []

@app.route("/")
def inicio():
    return render_template("inicio.html")

# operacion para importar excel
@app.route("/importar_excel",methods=["POST"])
def leer_excel():
    if request.method == "POST" :
        
        # iniciando la secuencia para leer el archivo
        archivo = request.files.get("archivo_a_subir")
        if archivo == None or archivo.filename == "":
            return redirect(url_for('listaproductos'))
        
        # si llego aca es que el archivo ya se subio al navegador
        ruta_excel =  "C:/ELITEC/VALIDACION_APLICACION"
        ruta_final = ruta_excel + "" + archivo.filename
        archivo.save(ruta_final)
        print("El archivo ha sido guardado")
        
        # limpio la lista para que no se repitan datos si importo otro archivo
        lista_productos.clear()

        # leo la hoja de Productos del excel
        excelProducto = pd.read_excel(ruta_final,sheet_name="Productos")
        
        # recorro fila por fila y voy creando los productos
        for dataProducto in excelProducto.values:
            # la data viene como: (codigo, nombre, fecha, cantidad, precio, subtotal)
            producto = Producto(
                idProducto=dataProducto[0],
                producto=dataProducto[1],
                fecha=pd.to_datetime(dataProducto[2]).date(),
                cantidad=dataProducto[3],
                precio=dataProducto[4],
                subtotal=dataProducto[5]
                )
            lista_productos.append(producto)

        return redirect(url_for('listaproductos'))
    
# operacion para listar los productos
@app.route("/listaproductos")
def listaproductos():
    # ventas agrupadas por fecha y producto
    ventas = obtener_resumen_ventas()

    # totales generales del mes
    total_cantidad = sum(v["cantidad"] for v in ventas)
    total_monto = sum(v["subtotal"] for v in ventas)

    return render_template("listaproductos.html", productos=ventas,
                           total_cantidad=total_cantidad, total_monto=total_monto)
    
def obtener_resumen_ventas():
    # acumulo por (fecha, producto) para sumar cantidades y subtotales
    resumen = {}
    for p in lista_productos:
        clave = (p.fecha, p.producto)
        if clave in resumen:
            resumen[clave]["cantidad"] += p.cantidad
            resumen[clave]["subtotal"] += p.subtotal
        else:
            resumen[clave] = {
                "codigo": p.idProducto,
                "producto": p.producto,
                "fecha": p.fecha,
                "cantidad": p.cantidad,
                "precio": p.precio,
                "subtotal": p.subtotal
            }

    # devuelvo ordenado por fecha
    return [resumen[clave] for clave in sorted(resumen)]

# operacion para el resumen de ventas
@app.route("/resumen")
def resumen():
    ventas = obtener_resumen_ventas()

    # separo las ventas por fecha para mostrarlas en grupos
    por_fecha = {}
    for v in ventas:
        if v["fecha"] not in por_fecha:
            por_fecha[v["fecha"]] = []
        por_fecha[v["fecha"]].append(v)

    # dentro de cada fecha ordeno por codigo
    fecha_grupos = []
    for fecha in sorted(por_fecha):
        productos = sorted(por_fecha[fecha], key=lambda x: x["codigo"])
        fecha_grupos.append({"fecha": fecha, "productos": productos})

    # totales del mes
    total_cantidad = sum(v["cantidad"] for v in ventas)
    total_monto = sum(v["subtotal"] for v in ventas)

    return render_template("resumen.html", grupos=fecha_grupos,
                           total_cantidad=total_cantidad, total_monto=total_monto)

# operacion para la estadistica 
@app.route("/estadistica")
def estadistica():
    # si no hay nada importado aviso
    if len(lista_productos) == 0:
        return render_template("estadistica.html", grafico="", mensaje="Primero importe el archivo Excel de ventas")

    # sumo las cantidades vendidas por producto
    totales = {}
    for p in lista_productos:
        if p.producto in totales:
            totales[p.producto]["cantidad"] += p.cantidad
        else:
            totales[p.producto] = {"codigo": p.idProducto, "cantidad": p.cantidad}

    # ordeno de mayor a menor y me quedo con los 5 primeros
    top5 = sorted(totales.items(), key=lambda x: x[1]["cantidad"], reverse=True)[:5]

    codigos = [x[1]["codigo"] for x in top5]
    cantidades = [x[1]["cantidad"] for x in top5]

    # grafico de barras: x = codigo, y = cantidad
    barras = px.bar(x=codigos, y=cantidades)
    # asigno pongo un color a cada barra
    colores = ["#636efa", "#03a840", "#a36a08", "#e04e4e", "#590da0"]
    barras.update_traces(marker_color=colores)
    barras.update_xaxes(categoryorder="array", categoryarray=codigos)
    barras.update_yaxes(gridcolor="#94a3b8", gridwidth=1)
    barras.update_layout(xaxis_title="Código de producto", yaxis_title="Cantidad vendida (unidades)",
                         showlegend=False)
    grafico = pio.to_html(barras, full_html=False)

    return render_template("estadistica.html", grafico=grafico)

if __name__ == "__main__":
    app.run(debug=True) 
