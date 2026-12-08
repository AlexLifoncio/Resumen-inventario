from dataclasses import dataclass
from datetime import date

@dataclass
class Producto:
    idProducto : int
    producto : str
    fecha : date
    cantidad : int
    precio : float 
    subtotal : float

