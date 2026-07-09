from django.db import models

from accounts.models import Medico


class Paciente(models.Model):
    """Dado ADMINISTRATIVO do paciente.

    Separação física (regra 1): esta tabela NUNCA guarda dado clínico.
    O que é clínico vive em clinico.DadosClinicos / clinico.Consulta.
    Se um select amplo vazar daqui, não expõe nada clínico.

    Dono (regra 2): 'medico' é o dono do registro. A secretária só alcança
    este model por vínculo, e apenas dados administrativos.
    """

    class Sexo(models.TextChoices):
        MASCULINO = 'M', 'Masculino'
        FEMININO = 'F', 'Feminino'
        OUTRO = 'O', 'Outro'

    medico = models.ForeignKey(
        Medico, on_delete=models.CASCADE, related_name='pacientes'
    )
    nome_completo = models.CharField(max_length=255)
    data_nascimento = models.DateField(null=True, blank=True)
    sexo = models.CharField(max_length=1, choices=Sexo.choices, blank=True)
    cpf = models.CharField(max_length=14, blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    celular = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    endereco = models.CharField(max_length=255, blank=True)
    convenio = models.CharField(max_length=120, blank=True)
    # Campo administrativo, editável pela secretária vinculada.
    comentario_secretaria = models.TextField(blank=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('nome_completo',)

    def __str__(self):
        return self.nome_completo
