from django.conf import settings
from django.db import models


class Mensagem(models.Model):
    """Comunicação OPERACIONAL entre médico e secretária vinculada.

    Não segue o padrão "dono" dos outros apps: há DOIS participantes
    (remetente e destinatário) e ambos leem e escrevem. O filtro de
    isolamento não é "registros do médico X", e sim "mensagens em que EU
    sou remetente OU destinatário".

    Uma mensagem só é válida entre um médico e uma secretária VINCULADOS
    entre si (via SecretariaMedico) — regra aplicada no serializer/permission,
    não no banco. O model já é o mesmo que seria com tempo real; por ora o
    front pergunta "tem nova?" por polling. Evolui pra Channels sem trocar
    o banco.
    """

    remetente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mensagens_enviadas',
    )
    destinatario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mensagens_recebidas',
    )
    conteudo = models.TextField()
    lida = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('criado_em',)

    def __str__(self):
        return f"{self.remetente} → {self.destinatario}"
