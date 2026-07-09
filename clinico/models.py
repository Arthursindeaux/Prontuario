from django.db import models

from accounts.models import Medico
from pacientes.models import Paciente


class DadosClinicos(models.Model):
    """Dado CLÍNICO consolidado do paciente (tabela separada da administrativa).

    O dono é alcançado por paciente.medico — fonte única da verdade, para não
    correr o risco de o dono clínico divergir do administrativo. Só o médico
    dono tem rota que chega aqui; secretária nunca.
    """

    paciente = models.OneToOneField(
        Paciente, on_delete=models.CASCADE, related_name='dados_clinicos'
    )
    comorbidades = models.TextField(blank=True)
    medicacoes_em_uso = models.TextField(blank=True)
    alergias = models.TextField(blank=True)
    habitos = models.TextField(blank=True)
    historico_familiar = models.TextField(blank=True)
    historico_medico = models.TextField(blank=True)
    conduta = models.TextField(blank=True)

    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Dados clínicos'
        verbose_name_plural = 'Dados clínicos'

    def __str__(self):
        return f"Dados clínicos de {self.paciente}"


class Consulta(models.Model):
    """Registro de uma consulta (dado clínico). Sempre atado a um paciente,
    cujo dono é o médico (paciente.medico)."""

    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='consultas'
    )
    data = models.DateTimeField(auto_now_add=True)
    historia = models.TextField(blank=True)
    conduta = models.TextField(blank=True)
    medicacoes = models.TextField(blank=True)
    observacoes = models.TextField(blank=True)

    class Meta:
        ordering = ('-data',)

    def __str__(self):
        return f"Consulta de {self.paciente} em {self.data:%d/%m/%Y}"


class ExameModelo(models.Model):
    """Molde REUTILIZÁVEL de exame do médico (dado CLÍNICO).

    Template do próprio médico (ex.: "Hemograma completo"), NÃO pertence a
    paciente — é reusado em vários pedidos. Só o médico dono alcança; a
    secretária NUNCA, nem a rota (IsMedicoDono barra com 403). NÃO vai para o
    admin do Django (ver clinico/admin.py).

    Dono (regra 2): 'medico' é o dono do registro e a base do filtro de
    queryset.
    """

    medico = models.ForeignKey(
        Medico, on_delete=models.CASCADE, related_name='exames_modelo'
    )
    nome = models.CharField(max_length=200)
    conteudo = models.TextField(blank=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('nome',)

    def __str__(self):
        return self.nome


class PedidoExame(models.Model):
    """Pedido de exame CONCRETO, atado a um paciente (dado CLÍNICO).

    A instância real (que pode ter vindo de um ExameModelo e sido ajustada).
    Só o médico dono alcança; a secretária NUNCA, nem a rota. NÃO vai para o
    admin do Django (ver clinico/admin.py).

    Dono (regra 2): 'medico' é o dono e a base do filtro de queryset. Fica
    redundante com paciente.medico de propósito: filtro direto e barato; a
    coerência (paciente e modelo_origem pertencem ao médico) é validada no
    serializer.
    """

    medico = models.ForeignKey(
        Medico, on_delete=models.CASCADE, related_name='pedidos_exame'
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name='pedidos_exame'
    )
    conteudo = models.TextField(blank=True)
    # Rastreia de qual molde veio, se veio de algum. SET_NULL: apagar o molde
    # não apaga o pedido já emitido.
    modelo_origem = models.ForeignKey(
        ExameModelo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pedidos',
    )

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-criado_em',)

    def __str__(self):
        return f"Pedido de exame — {self.paciente}"
