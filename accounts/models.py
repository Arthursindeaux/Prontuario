from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Usuário do sistema. Espelha a tabela 'profiles' do documento:
    guarda o papel (médico ou secretária) além dos dados de auth."""

    class Papel(models.TextChoices):
        MEDICO = 'MEDICO', 'Médico'
        SECRETARIA = 'SECRETARIA', 'Secretária'

    papel = models.CharField(max_length=10, choices=Papel.choices)
    nome_completo = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.username} ({self.get_papel_display()})"


class Medico(models.Model):
    """Dados do médico. É o 'dono' de todos os registros clínicos e
    administrativos. Possui um PIN de 6 dígitos único para vínculo."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='medico'
    )
    pin = models.CharField(max_length=6, unique=True)

    def __str__(self):
        return f"Dr(a). {self.user.nome_completo or self.user.username}"


class SecretariaMedico(models.Model):
    """Vínculo N:N entre secretária e médicos. É a chave que as
    permissões consultam para liberar acesso administrativo."""

    secretaria = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='vinculos'
    )
    medico = models.ForeignKey(
        Medico, on_delete=models.CASCADE, related_name='secretarias'
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('secretaria', 'medico')

    def __str__(self):
        return f"{self.secretaria.username} → {self.medico}"