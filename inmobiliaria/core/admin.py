from django.contrib import admin, messages
from .models import Proyecto, Lote, Cliente, Venta, Cuota, Pago
from .services import revertir_venta

class LoteInline(admin.TabularInline):
    model = Lote
    extra = 1
    readonly_fields = ('estado',)

@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    inlines = [LoteInline]
    list_display = ('nombre', 'ubicacion')
    search_fields = ['nombre']

class CuotaInline(admin.TabularInline):
    model = Cuota
    extra = 0
    readonly_fields = ('numero_cuota', 'monto', 'fecha_vencimiento', 'estado')

@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ('id', 'lote', 'cliente', 'tipo_venta', 'fecha_venta', 'precio_final')
    list_filter = ('tipo_venta', 'fecha_venta')
    raw_id_fields = ('cliente', 'lote')
    search_fields = ['cliente__nombre_completo', 'lote__numero_lote', 'id']
    inlines = [CuotaInline]
    actions = ['revertir_ventas_action']

    def revertir_ventas_action(self, request, queryset):
        for venta in queryset:
            try:
                revertir_venta(venta)
                self.message_user(request, f"La venta {venta.id} ha sido revertida exitosamente.", messages.SUCCESS)
            except Exception as e:
                self.message_user(request, f"Error al revertir la venta {venta.id}: {e}", messages.ERROR)
    revertir_ventas_action.short_description = "Revertir ventas seleccionadas"

@admin.register(Lote)
class LoteAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'proyecto', 'estado', 'precio')
    list_filter = ('estado', 'proyecto')
    search_fields = ('numero_lote', 'manzana', 'proyecto__nombre')

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'dni', 'telefono', 'email')
    search_fields = ('nombre_completo', 'dni')

from .models import Comision

@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cuota', 'monto', 'fecha_pago', 'metodo_pago')
    list_filter = ('fecha_pago', 'metodo_pago')
    search_fields = ('cuota__venta__id', 'cuota__venta__cliente__nombre_completo')
    raw_id_fields = ('cuota',)

@admin.register(Cuota)
class CuotaAdmin(admin.ModelAdmin):
    list_display = ('id', 'venta', 'numero_cuota', 'monto', 'fecha_vencimiento', 'estado')
    list_filter = ('estado', 'fecha_vencimiento')
    search_fields = ('venta__id',)
    raw_id_fields = ('venta',)

@admin.register(Comision)
class ComisionAdmin(admin.ModelAdmin):
    list_display = ('id', 'venta', 'promotor', 'monto', 'estado', 'fecha_creacion')
    list_filter = ('estado', 'promotor')
    search_fields = ('venta__id', 'promotor__username')
    raw_id_fields = ('venta', 'promotor')
    actions = ['marcar_como_pagada']

    def marcar_como_pagada(self, request, queryset):
        queryset.update(estado='pagada')
        self.message_user(request, "Las comisiones seleccionadas han sido marcadas como pagadas.", messages.SUCCESS)
    marcar_como_pagada.short_description = "Marcar comisiones como pagadas"