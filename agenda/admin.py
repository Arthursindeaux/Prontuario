from django.contrib import admin

from .models import Agendamento


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = ('data_hora', 'paciente', 'medico', 'tipo', 'status')
    list_filter = ('medico', 'status', 'tipo')
    search_fields = ('paciente__nome_completo', 'convenio', 'telefone')
    date_hierarchy = 'data_hora'
