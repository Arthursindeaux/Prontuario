from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, Medico, SecretariaMedico


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin do usuário customizado, com o campo 'papel' visível."""

    list_display = ('username', 'nome_completo', 'papel', 'email', 'is_staff')
    list_filter = ('papel', 'is_staff', 'is_active')

    # Adiciona os campos customizados às seções do formulário de edição
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Dados do Prontuário', {'fields': ('papel', 'nome_completo')}),
    )
    # E ao formulário de criação
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Dados do Prontuário', {'fields': ('papel', 'nome_completo')}),
    )


@admin.register(Medico)
class MedicoAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'pin')
    search_fields = ('user__username', 'user__nome_completo', 'pin')


@admin.register(SecretariaMedico)
class SecretariaMedicoAdmin(admin.ModelAdmin):
    list_display = ('secretaria', 'medico', 'criado_em')
    list_filter = ('criado_em',)