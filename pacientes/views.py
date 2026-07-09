from rest_framework import viewsets

from accounts.permissions import (
    IsMedicoOuSecretariaVinculada,
    is_medico,
    is_secretaria,
    medico_ids_da_secretaria,
)
from .models import Paciente
from .serializers import PacienteSerializer


class PacienteViewSet(viewsets.ModelViewSet):
    """CRUD de dados administrativos. Médico dono e secretária vinculada."""

    serializer_class = PacienteSerializer
    permission_classes = [IsMedicoOuSecretariaVinculada]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return Paciente.objects.filter(medico=user.medico)
        if is_secretaria(user):
            return Paciente.objects.filter(
                medico_id__in=medico_ids_da_secretaria(user)
            )
        # Papel desconhecido: nada.
        return Paciente.objects.none()
