from collections import defaultdict
from datetime import datetime
from django.db.models import Sum, Count
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from .models import Proyecto, Lote, Venta, Cuota, Pago

def plano_disponibilidad(request, proyecto_id):
    proyecto = get_object_or_404(Proyecto, id=proyecto_id)
    lotes = Lote.objects.filter(proyecto=proyecto).order_by('manzana', 'numero_lote')

    lotes_por_manzana = defaultdict(list)
    for lote in lotes:
        lotes_por_manzana[lote.manzana].append(lote)

    context = {
        'proyecto': proyecto,
        'lotes_por_manzana': dict(lotes_por_manzana),
    }
    return render(request, 'core/plano_disponibilidad.html', context)

def generar_contrato(request, venta_id):
    venta = get_object_or_404(Venta.objects.select_related('cliente', 'lote__proyecto'), id=venta_id)
    context = {
        'venta': venta,
    }
    return render(request, 'core/contrato_venta.html', context)

def generar_recibo(request, pago_id):
    pago = get_object_or_404(Pago.objects.select_related('cuota__venta__cliente'), id=pago_id)
    context = {
        'pago': pago,
    }
    return render(request, 'core/recibo_pago.html', context)

def reporte_cuentas_por_cobrar(request):
    today = timezone.now().date()
    cuotas_pendientes = Cuota.objects.filter(estado='pendiente').select_related(
        'venta__cliente', 'venta__lote'
    ).order_by('fecha_vencimiento')

    cuotas_vencidas = cuotas_pendientes.filter(fecha_vencimiento__lt=today)
    cuotas_por_vencer = cuotas_pendientes.filter(fecha_vencimiento__gte=today)

    context = {
        'cuotas_vencidas': cuotas_vencidas,
        'cuotas_por_vencer': cuotas_por_vencer,
        'total_vencido': sum(c.monto for c in cuotas_vencidas),
        'total_por_vencer': sum(c.monto for c in cuotas_por_vencer),
    }
    return render(request, 'core/reporte_cuentas_por_cobrar.html', context)

def reportes_dashboard(request):
    return render(request, 'core/reportes_dashboard.html')

def reporte_ventas(request):
    ventas = Venta.objects.select_related('lote__proyecto', 'promotor').all()

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if start_date:
        ventas = ventas.filter(fecha_venta__gte=start_date)
    if end_date:
        ventas = ventas.filter(fecha_venta__lte=end_date)

    total_ventas = ventas.count()
    monto_total_vendido = ventas.aggregate(total=Sum('precio_final'))['total'] or 0

    ventas_por_proyecto = ventas.values('lote__proyecto__nombre').annotate(
        cantidad=Count('id'),
        monto=Sum('precio_final')
    ).order_by('-cantidad')

    ventas_por_promotor = ventas.filter(promotor__isnull=False).values('promotor__username').annotate(
        cantidad=Count('id'),
        monto=Sum('precio_final')
    ).order_by('-cantidad')

    context = {
        'ventas': ventas,
        'total_ventas': total_ventas,
        'monto_total_vendido': monto_total_vendido,
        'ventas_por_proyecto': ventas_por_proyecto,
        'ventas_por_promotor': ventas_por_promotor,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'core/reporte_ventas.html', context)