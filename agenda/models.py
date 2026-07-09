from django.db import models

from accounts.models import Medico
from pacientes.models import Paciente


class TipoAgendamento(models.TextChoices):
    PRIMEIRA_CONSULTA = 'PRIMEIRA_CONSULTA', 'Primeira consulta'
    RETORNO = 'RETORNO', 'Retorno'
    REVISAO = 'REVISAO', 'Revisão'


class StatusAgendamento(models.TextChoices):
    AGENDADO = 'AGENDADO', 'Agendado'
    CHEGOU = 'CHEGOU', 'Chegou'
    EM_ATENDIMENTO = 'EM_ATENDIMENTO', 'Em atendimento'
    CONCLUIDO = 'CONCLUIDO', 'Concluído'
    FALTOU = 'FALTOU', 'Faltou'
    ATRASADO = 'ATRASADO', 'Atrasado'


# Fluxo esperado: AGENDADO → CHEGOU → EM_ATENDIMENTO → CONCLUIDO, com desvios
# para FALTOU e ATRASADO. Mapa de transições permitidas (simples e testável).
# CONCLUIDO e FALTOU são terminais.
TRANSICOES_VALIDAS = {
    StatusAgendamento.AGENDADO: {
        StatusAgendamento.CHEGOU,
        StatusAgendamento.FALTOU,
        StatusAgendamento.ATRASADO,
    },
    StatusAgendamento.ATRASADO: {
        StatusAgendamento.CHEGOU,
        StatusAgendamento.FALTOU,
    },
    StatusAgendamento.CHEGOU: {
        StatusAgendamento.EM_ATENDIMENTO,
        StatusAgendamento.FALTOU,
    },
    StatusAgendamento.EM_ATENDIMENTO: {
        StatusAgendamento.CONCLUIDO,
    },
    StatusAgendamento.CONCLUIDO: set(),
    StatusAgendamento.FALTOU: set(),
}


class Agendamento(models.Model):
    """Dado ADMINISTRATIVO: um horário na agenda do médico.

    Diferente do clínico, a secretária VINCULADA também acessa (mesma regra
    de Paciente): o acesso administrativo é permitido por vínculo.

    Dono (regra 2): 'medico' é o dono do registro e a base do filtro de
    queryset. A secretária só alcança agendamentos dos médicos aos quais
    está vinculada.

    Encaixe / double-booking: NÃO há unique em (medico, data_hora) — dois
    agendamentos podem dividir o mesmo horário. Ver a propriedade
    `compartilhado`.
    """

    # Aliases para acesso via Agendamento.Tipo / Agendamento.Status, mantendo
    # os TextChoices em nível de módulo para poderem ser referenciados no
    # CheckConstraint da Meta (escopo de classe aninhada não enxerga a classe).
    Tipo = TipoAgendamento
    Status = StatusAgendamento

    medico = models.ForeignKey(
        Medico, on_delete=models.CASCADE, related_name='agendamentos'
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='agendamentos'
    )
    data_hora = models.DateTimeField()
    tipo = models.CharField(max_length=20, choices=TipoAgendamento.choices)
    status = models.CharField(
        max_length=20,
        choices=StatusAgendamento.choices,
        default=StatusAgendamento.AGENDADO,
    )
    telefone = models.CharField(max_length=20, blank=True)
    convenio = models.CharField(max_length=120, blank=True)
    comentario_admin = models.TextField(blank=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('data_hora',)
        constraints = [
            # Garantia no banco de que status ∈ choices.
            models.CheckConstraint(
                condition=models.Q(status__in=StatusAgendamento.values),
                name='agenda_status_valido',
            ),
        ]

    def __str__(self):
        return f"{self.paciente} — {self.data_hora:%d/%m/%Y %H:%M}"

    @property
    def compartilhado(self):
        """True quando há OUTRO agendamento do mesmo médico no mesmo horário
        (encaixe). Somente-leitura, derivado por consulta."""
        if self.medico_id is None or self.data_hora is None:
            return False
        return (
            Agendamento.objects.filter(
                medico_id=self.medico_id, data_hora=self.data_hora
            )
            .exclude(pk=self.pk)
            .exists()
        )

    def pode_transicionar_para(self, novo_status):
        """True se a transição do status atual para `novo_status` é válida.
        Transição para o mesmo status é sempre permitida (no-op)."""
        if novo_status == self.status:
            return True
        return novo_status in TRANSICOES_VALIDAS.get(self.status, set())
