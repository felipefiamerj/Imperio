from django.contrib import admin
from .models import CsvLocal
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    Localizacao, AccessPoint, Aci, Arista, Corporativo, Engenharia,
    Seguranca, Switches, Portas, UserProfile, Chamado, AtualizacaoChamado
)

# Inline para mostrar o perfil do usuário dentro da página de edição do User
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Perfil'
    fk_name = 'user'

# Define um novo User admin
class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)

# Re-registra o User admin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# ==============================
# CONFIGURAÇÕES DE EXIBIÇÃO (sem usar @admin.register)
# ==============================

# Localizacao
class LocalizacaoAdmin(admin.ModelAdmin):
    list_display = ['nome', 'descricao']
    search_fields = ['nome']
    ordering = ['nome']

# AccessPoint
class AccessPointAdmin(admin.ModelAdmin):
    list_display = ['hostname', 'modelo', 'ip', 'sala_tecnica', 'localizacao', 'interface']
    list_filter = ['localizacao', 'sala_tecnica']
    search_fields = ['hostname', 'modelo', 'ip', 'serial_number']

# Switches
class SwitchesAdmin(admin.ModelAdmin):
    list_display = ['hostname', 'name', 'modelo', 'ip', 'sala_tecnica', 'rack', 'grupo', 'localizacao']
    list_filter = ['localizacao', 'grupo', 'sala_tecnica']
    search_fields = ['hostname', 'name', 'modelo', 'serial_number', 'ip', 'patrimonio']

# Equipamentos genéricos com IOS
class IOSAdmin(admin.ModelAdmin):
    list_display = ['hostname', 'modelo', 'ip', 'sala_tecnica', 'localizacao', 'ios']
    list_filter = ['localizacao']
    search_fields = ['hostname', 'modelo', 'ip']

# Equipamentos simples
class SimpleEquipAdmin(admin.ModelAdmin):
    list_display = ['hostname', 'modelo', 'ip', 'sala_tecnica', 'localizacao']
    list_filter = ['localizacao']
    search_fields = ['hostname', 'modelo', 'ip']

# Portas
class PortasAdmin(admin.ModelAdmin):
    list_display = ['nome', 'switch', 'utilizacao', 'localizacao']
    list_filter = ['localizacao']
    search_fields = ['nome', 'utilizacao']
    autocomplete_fields = ['switch']

# Chamado
class ChamadoAdmin(admin.ModelAdmin):
    list_display = ['id', 'titulo', 'status', 'prioridade', 'categoria', 'solicitante', 'atribuido_a', 'data_abertura']
    list_filter = ['status', 'prioridade', 'categoria', 'data_abertura']
    search_fields = ['titulo', 'id_chamado_externo', 'solicitante__username']
    ordering = ['-data_abertura']

# AtualizacaoChamado
class AtualizacaoChamadoAdmin(admin.ModelAdmin):
    list_display = ['chamado', 'autor', 'data_criacao']
    list_filter = ['data_criacao']
    search_fields = ['anotacao', 'chamado__titulo']
    ordering = ['-data_criacao']

# ==============================
# REGISTRO (mantendo seu estilo)
# ==============================
admin.site.register(Localizacao, LocalizacaoAdmin)
admin.site.register(Switches, SwitchesAdmin)
admin.site.register(AccessPoint, AccessPointAdmin)
admin.site.register(Aci, SimpleEquipAdmin)
admin.site.register(Arista, SimpleEquipAdmin)
admin.site.register(Corporativo, IOSAdmin)
admin.site.register(Engenharia, IOSAdmin)
admin.site.register(Seguranca, SimpleEquipAdmin)
admin.site.register(Portas, PortasAdmin)
admin.site.register(Chamado, ChamadoAdmin)
admin.site.register(AtualizacaoChamado, AtualizacaoChamadoAdmin)