from rest_framework import viewsets

from accounts.permissions import IsMedicoDono, is_medico
from .models import DadosClinicos, Consulta
from .serializers import DadosClinicosSerializer, ConsultaSerializer


class DadosClinicosViewSet(viewsets.ModelViewSet):
    """CRUD de dados clínicos. SÓ o médico dono — secretária nunca chega aqui
    (IsMedicoDono barra com 403; o queryset abaixo é vazio de qualquer forma)."""

    serializer_class = DadosClinicosSerializer
    permission_classes = [IsMedicoDono]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return DadosClinicos.objects.filter(paciente__medico=user.medico)
        return DadosClinicos.objects.none()


class ConsultaViewSet(viewsets.ModelViewSet):
    """CRUD de consultas (dado clínico). Mesma trava dupla acima."""

    serializer_class = ConsultaSerializer
    permission_classes = [IsMedicoDono]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return Consulta.objects.filter(paciente__medico=user.medico)
        return Consulta.objects.none()
