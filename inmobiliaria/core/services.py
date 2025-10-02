from datetime import date
from decimal import Decimal
from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.db.models import Sum
from .models import Venta, Lote, Cuota, Pago, Comision

@transaction.atomic
def crear_venta(cliente, lote, tipo_venta, precio_final, promotor=None, numero_cuotas=None, monto_cuota=None, fecha_inicio_pago=None):
    """
    Crea una nueva venta, actualiza el estado del lote, genera la comisión y el plan de pagos.
    """
    if lote.estado != 'disponible':
        raise ValueError("El lote no está disponible para la venta.")

    # Crear la venta
    venta = Venta.objects.create(
        cliente=cliente,
        lote=lote,
        tipo_venta=tipo_venta,
        precio_final=precio_final,
        promotor=promotor
    )

    # Actualizar estado del lote
    lote.estado = 'vendido'
    lote.save()

    # Generar comisión si hay promotor
    if promotor:
        monto_comision = precio_final * Decimal('0.025') # 2.5% de comisión
        Comision.objects.create(
            venta=venta,
            promotor=promotor,
            monto=monto_comision
        )

    # Generar plan de pagos si es a plazos
    if tipo_venta == 'plazos':
        if not all([numero_cuotas, monto_cuota, fecha_inicio_pago]):
            raise ValueError("Para ventas a plazos, se requiere número de cuotas, monto de cuota y fecha de inicio de pago.")

        generar_plan_de_pagos(venta, numero_cuotas, monto_cuota, fecha_inicio_pago)

    return venta

def generar_plan_de_pagos(venta, numero_cuotas, monto_cuota, fecha_inicio_pago):
    """
    Genera las cuotas para una venta a plazos.
    """
    for i in range(1, numero_cuotas + 1):
        fecha_vencimiento = fecha_inicio_pago + relativedelta(months=i-1)
        Cuota.objects.create(
            venta=venta,
            numero_cuota=i,
            fecha_vencimiento=fecha_vencimiento,
            monto=monto_cuota
        )

@transaction.atomic
def registrar_pago(cuota, monto, metodo_pago='Efectivo'):
    """
    Registra un pago para una cuota y actualiza el estado de la cuota si está completamente pagada.
    """
    if cuota.estado == 'pagado':
        raise ValueError("La cuota ya ha sido pagada en su totalidad.")

    pago = Pago.objects.create(
        cuota=cuota,
        monto=monto,
        metodo_pago=metodo_pago
    )

    # Actualizar estado de la cuota
    total_pagado = cuota.pagos.aggregate(total=Sum('monto'))['total'] or 0
    if total_pagado >= cuota.monto:
        cuota.estado = 'pagado'
        cuota.save()

    return pago

@transaction.atomic
def reprogramar_pagos(venta, nueva_fecha_inicio):
    """
    Reprograma las fechas de vencimiento de las cuotas pendientes de una venta.
    """
    cuotas_pendientes = venta.cuotas.filter(estado='pendiente').order_by('numero_cuota')

    if not cuotas_pendientes.exists():
        raise ValueError("No hay cuotas pendientes para reprogramar.")

    for i, cuota in enumerate(cuotas_pendientes):
        cuota.fecha_vencimiento = nueva_fecha_inicio + relativedelta(months=i)
        cuota.save()

    return venta

@transaction.atomic
def transferir_titularidad(venta, nuevo_cliente):
    """
    Transfiere la titularidad de una venta a un nuevo cliente.
    """
    venta.cliente = nuevo_cliente
    venta.save()

    return venta

@transaction.atomic
def revertir_venta(venta):
    """
    Revierte una venta, liberando el lote y eliminando las cuotas y pagos asociados.
    """
    lote = venta.lote

    # Suprimir la comisión asociada, si existe
    if hasattr(venta, 'comision'):
        venta.comision.delete()

    # Los pagos se eliminan en cascada al eliminar las cuotas
    venta.cuotas.all().delete()

    # Liberar el lote
    lote.estado = 'disponible'
    lote.save()

    # Finalmente, eliminar la venta
    venta_id = venta.id
    venta.delete()

    return venta_id