from django.contrib import admin

from .models import Paciente


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ('nome_completo', 'medico', 'convenio', 'celular')
    list_filter = ('medico', 'convenio')
    search_fields = ('nome_completo', 'cpf', 'email')
