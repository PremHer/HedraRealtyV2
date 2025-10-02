from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('proyecto/<int:proyecto_id>/disponibilidad/', views.plano_disponibilidad, name='plano_disponibilidad'),
    path('venta/<int:venta_id>/contrato/', views.generar_contrato, name='generar_contrato'),
    path('pago/<int:pago_id>/recibo/', views.generar_recibo, name='generar_recibo'),
    path('reportes/', views.reportes_dashboard, name='reportes_dashboard'),
    path('reportes/cuentas-por-cobrar/', views.reporte_cuentas_por_cobrar, name='reporte_cuentas_por_cobrar'),
    path('reportes/ventas/', views.reporte_ventas, name='reporte_ventas'),
]