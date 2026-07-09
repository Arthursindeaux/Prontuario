from django.db import models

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
