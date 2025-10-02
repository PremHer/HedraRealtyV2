from django.db import models
from django.contrib.auth.models import User

class Proyecto(models.Model):
    nombre = models.CharField(max_length=200)
    ubicacion = models.CharField(max_length=300)
    descripcion = models.TextField()

    def __str__(self):
        return self.nombre

class Lote(models.Model):
    ESTADO_CHOICES = (
        ('disponible', 'Disponible'),
        ('vendido', 'Vendido'),
        ('reservado', 'Reservado'),
    )
    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='lotes')
    manzana = models.CharField(max_length=50)
    numero_lote = models.CharField(max_length=50)
    area = models.DecimalField(max_digits=10, decimal_places=2)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='disponible')

    def __str__(self):
        return f"{self.proyecto.nombre} - Mz: {self.manzana} Lt: {self.numero_lote}"

class Cliente(models.Model):
    nombre_completo = models.CharField(max_length=200)
    dni = models.CharField(max_length=8, unique=True)
    direccion = models.CharField(max_length=300)
    telefono = models.CharField(max_length=20)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.nombre_completo

class Venta(models.Model):
    TIPO_VENTA_CHOICES = (
        ('contado', 'Contado'),
        ('plazos', 'A Plazos'),
    )
    lote = models.OneToOneField(Lote, on_delete=models.CASCADE)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    tipo_venta = models.CharField(max_length=20, choices=TIPO_VENTA_CHOICES)
    fecha_venta = models.DateField(auto_now_add=True)
    precio_final = models.DecimalField(max_digits=10, decimal_places=2)
    promotor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ventas_promotor')

    def __str__(self):
        return f"Venta de {self.lote} a {self.cliente}"

class Cuota(models.Model):
    ESTADO_CHOICES = (
        ('pendiente', 'Pendiente'),
        ('pagado', 'Pagado'),
    )
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='cuotas')
    numero_cuota = models.IntegerField()
    fecha_vencimiento = models.DateField()
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')

    def __str__(self):
        return f"Cuota {self.numero_cuota} de {self.venta}"

class Pago(models.Model):
    cuota = models.ForeignKey(Cuota, on_delete=models.CASCADE, related_name='pagos')
    fecha_pago = models.DateField(auto_now_add=True)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    metodo_pago = models.CharField(max_length=50, default='Efectivo') # Ej: Efectivo, Transferencia, etc.

    def __str__(self):
        return f"Pago de S/ {self.monto} para {self.cuota}"

class Comision(models.Model):
    ESTADO_CHOICES = (
        ('pendiente', 'Pendiente'),
        ('pagada', 'Pagada'),
    )
    venta = models.OneToOneField(Venta, on_delete=models.CASCADE, related_name='comision')
    promotor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comisiones')
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_creacion = models.DateField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')

    def __str__(self):
        return f"Comisión de S/ {self.monto} para {self.promotor.username} por venta {self.venta.id}"