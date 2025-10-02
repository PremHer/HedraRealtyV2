from django.test import TestCase
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import date, timedelta
from .models import Proyecto, Lote, Cliente, Venta, Cuota
from .services import crear_venta, registrar_pago, reprogramar_pagos, transferir_titularidad, revertir_venta

class CoreServicesTest(TestCase):
    def setUp(self):
        self.promotor = User.objects.create_user(username='promotor_test', password='password')
        self.cliente1 = Cliente.objects.create(nombre_completo='Cliente Uno', dni='12345678', email='cliente1@test.com')
        self.cliente2 = Cliente.objects.create(nombre_completo='Cliente Dos', dni='87654321', email='cliente2@test.com')
        self.proyecto = Proyecto.objects.create(nombre='Mi Proyecto de Prueba')
        self.lote = Lote.objects.create(
            proyecto=self.proyecto,
            manzana='A',
            numero_lote='1',
            area=Decimal('120.00'),
            precio=Decimal('50000.00'),
            estado='disponible'
        )

    def test_crear_venta_contado(self):
        """Prueba la creación de una venta al contado y la generación de comisión."""
        venta = crear_venta(
            cliente=self.cliente1,
            lote=self.lote,
            tipo_venta='contado',
            precio_final=self.lote.precio,
            promotor=self.promotor
        )
        self.assertEqual(Venta.objects.count(), 1)
        self.assertEqual(venta.cliente, self.cliente1)
        self.lote.refresh_from_db()
        self.assertEqual(self.lote.estado, 'vendido')
        self.assertTrue(hasattr(venta, 'comision'))
        self.assertEqual(venta.comision.monto, self.lote.precio * Decimal('0.025'))

    def test_crear_venta_plazos(self):
        """Prueba la creación de una venta a plazos y la generación del plan de pagos."""
        venta = crear_venta(
            cliente=self.cliente1,
            lote=self.lote,
            tipo_venta='plazos',
            precio_final=Decimal('52000.00'),
            numero_cuotas=12,
            monto_cuota=Decimal('500.00'),
            fecha_inicio_pago=date.today()
        )
        self.assertEqual(venta.cuotas.count(), 12)
        self.assertEqual(venta.cuotas.first().numero_cuota, 1)
        self.assertEqual(venta.cuotas.last().numero_cuota, 12)

    def test_registrar_pago(self):
        """Prueba el registro de un pago y la actualización del estado de la cuota."""
        venta = crear_venta(
            cliente=self.cliente1, lote=self.lote, tipo_venta='plazos',
            precio_final=Decimal('52000.00'), numero_cuotas=1, monto_cuota=Decimal('100.00'),
            fecha_inicio_pago=date.today()
        )
        cuota = venta.cuotas.first()
        self.assertEqual(cuota.estado, 'pendiente')

        registrar_pago(cuota=cuota, monto=Decimal('100.00'))
        cuota.refresh_from_db()
        self.assertEqual(cuota.estado, 'pagado')
        self.assertEqual(cuota.pagos.count(), 1)

    def test_revertir_venta(self):
        """Prueba la reversión de una venta, liberando el lote y eliminando datos."""
        venta = crear_venta(
            cliente=self.cliente1, lote=self.lote, tipo_venta='contado',
            precio_final=self.lote.precio, promotor=self.promotor
        )
        venta_id = venta.id
        self.assertEqual(Lote.objects.get(id=self.lote.id).estado, 'vendido')

        revertir_venta(venta)

        self.assertFalse(Venta.objects.filter(id=venta_id).exists())
        self.lote.refresh_from_db()
        self.assertEqual(self.lote.estado, 'disponible')
        self.assertFalse(Cuota.objects.filter(venta__id=venta_id).exists())

    def test_transferir_titularidad(self):
        """Prueba la transferencia de titularidad de una venta."""
        venta = crear_venta(
            cliente=self.cliente1, lote=self.lote, tipo_venta='contado', precio_final=self.lote.precio
        )
        self.assertEqual(venta.cliente, self.cliente1)

        transferir_titularidad(venta, self.cliente2)
        venta.refresh_from_db()
        self.assertEqual(venta.cliente, self.cliente2)

    def test_reprogramar_pagos(self):
        """Prueba la reprogramación de fechas de pago de cuotas pendientes."""
        venta = crear_venta(
            cliente=self.cliente1, lote=self.lote, tipo_venta='plazos',
            precio_final=Decimal('52000.00'), numero_cuotas=2, monto_cuota=Decimal('100.00'),
            fecha_inicio_pago=date.today()
        )
        nueva_fecha_inicio = date.today() + timedelta(days=30)

        reprogramar_pagos(venta, nueva_fecha_inicio)

        cuotas = venta.cuotas.order_by('numero_cuota')
        self.assertEqual(cuotas[0].fecha_vencimiento, nueva_fecha_inicio)
        self.assertEqual(cuotas[1].fecha_vencimiento.month, (nueva_fecha_inicio.month % 12) + 1)

class CoreViewsTest(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(nombre_completo='Test Client', dni='11223344')
        self.proyecto = Proyecto.objects.create(nombre='Test Project')
        self.lote = Lote.objects.create(proyecto=self.proyecto, manzana='A', numero_lote='1', area=100, precio=10000)
        self.venta = Venta.objects.create(lote=self.lote, cliente=self.cliente, tipo_venta='contado', precio_final=10000)

    def test_reportes_dashboard_view(self):
        response = self.client.get('/reportes/')
        self.assertEqual(response.status_code, 200)

    def test_reporte_cuentas_por_cobrar_view(self):
        response = self.client.get('/reportes/cuentas-por-cobrar/')
        self.assertEqual(response.status_code, 200)

    def test_reporte_ventas_view(self):
        response = self.client.get('/reportes/ventas/')
        self.assertEqual(response.status_code, 200)