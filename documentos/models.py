from django.db import models

from accounts.models import Medico
from pacientes.models import Paciente


class Documento(models.Model):
    """Dado CLÍNICO: documento redigido pelo médico (receita, atestado, etc.).

    Tabela clínica, separada do administrativo. Só o médico dono alcança —
    a secretária NUNCA, nem a rota (IsMedicoDono barra com 403). NÃO vai
    para o admin do Django (ver documentos/admin.py).

    Dono (regra 2): 'medico' é o dono do registro e a base do filtro de
    queryset. Fica redundante com paciente.medico de propósito: o filtro é
    direto e barato, e a coerência (paciente pertence ao médico) é validada
    no serializer.
    """

    class Tipo(models.TextChoices):
        RECEITA = 'RECEITA', 'Receita'
        ATESTADO = 'ATESTADO', 'Atestado'
        RELATORIO = 'RELATORIO', 'Relatório'
        DECLARACAO = 'DECLARACAO', 'Declaração'

    medico = models.ForeignKey(
        Medico, on_delete=models.CASCADE, related_name='documentos'
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='documentos'
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    conteudo = models.TextField(blank=True)
    # Reservado para o passo 6 (WeasyPrint gera o PDF). Vazio por enquanto.
    pdf_url = models.URLField(blank=True)
    # Flag para assinatura ICP-Brasil na fase final.
    assinado = models.BooleanField(default=False)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-criado_em',)

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.paciente}"
