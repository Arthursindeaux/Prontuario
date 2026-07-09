from rest_framework import viewsets

from accounts.permissions import IsMedicoDono, is_medico
from .models import DadosClinicos, Consulta, ExameModelo, PedidoExame
from .serializers import (
    DadosClinicosSerializer,
    ConsultaSerializer,
    ExameModeloSerializer,
    PedidoExameSerializer,
)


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


class ExameModeloViewSet(viewsets.ModelViewSet):
    """CRUD de modelos de exame (dado CLÍNICO). SÓ o médico dono — secretária
    nunca chega aqui (IsMedicoDono barra com 403; o queryset abaixo é vazio de
    qualquer forma). Fail closed."""

    serializer_class = ExameModeloSerializer
    permission_classes = [IsMedicoDono]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return ExameModelo.objects.filter(medico=user.medico)
        return ExameModelo.objects.none()


class PedidoExameViewSet(viewsets.ModelViewSet):
    """CRUD de pedidos de exame (dado CLÍNICO). Mesma trava dupla acima."""

    serializer_class = PedidoExameSerializer
    permission_classes = [IsMedicoDono]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return PedidoExame.objects.filter(medico=user.medico)
        return PedidoExame.objects.none()
