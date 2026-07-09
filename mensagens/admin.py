from django.contrib import admin

from .models import Mensagem


# Mensagem é comunicação administrativa/operacional (não dado clínico), então
# admin é permitido — ao contrário de clinico/documentos. Porém o CONTEÚDO pode
# ser sensível na prática: expomos só metadados (quem, quando, lida) no admin,
# nunca o corpo em list/search, e tornamos tudo read-only para não permitir
# forjar/editar mensagem pela interface de administração.
@admin.register(Mensagem)
class MensagemAdmin(admin.ModelAdmin):
    list_display = ('id', 'remetente', 'destinatario', 'lida', 'criado_em')
    list_filter = ('lida', 'criado_em')
    readonly_fields = ('remetente', 'destinatario', 'conteudo', 'lida',
                       'criado_em')

    def has_add_permission(self, request):
        return False
