from rest_framework import viewsets, status as http_status
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import (
    IsMedicoOuSecretariaVinculada,
    is_medico,
    is_secretaria,
    medico_ids_da_secretaria,
)
from .models import Agendamento, StatusAgendamento
from .serializers import AgendamentoSerializer


class AgendamentoViewSet(viewsets.ModelViewSet):
    """CRUD da agenda (dado ADMINISTRATIVO). Médico dono e secretária vinculada.

    Mesmo padrão de isolamento de Paciente: get_queryset filtra por dono e a
    permission trava por objeto. Fora do vínculo → queryset vazio (fail closed).
    """

    serializer_class = AgendamentoSerializer
    permission_classes = [IsMedicoOuSecretariaVinculada]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return Agendamento.objects.filter(medico=user.medico)
        if is_secretaria(user):
            return Agendamento.objects.filter(
                medico_id__in=medico_ids_da_secretaria(user)
            )
        # Papel desconhecido: nada.
        return Agendamento.objects.none()

    def _transicionar(self, request, novo_status):
        """Aplica uma transição de status validada pelo fluxo do model.
        get_object() já respeita o queryset isolado + has_object_permission."""
        agendamento = self.get_object()
        if not agendamento.pode_transicionar_para(novo_status):
            return Response(
                {
                    'status': (
                        f'Transição inválida de {agendamento.status} '
                        f'para {novo_status}.'
                    )
                },
                status=http_status.HTTP_400_BAD_REQUEST,
            )
        agendamento.status = novo_status
        agendamento.save(update_fields=['status', 'atualizado_em'])
        serializer = self.get_serializer(agendamento)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def marcar_chegada(self, request, pk=None):
        return self._transicionar(request, StatusAgendamento.CHEGOU)

    @action(detail=True, methods=['post'])
    def iniciar_atendimento(self, request, pk=None):
        return self._transicionar(request, StatusAgendamento.EM_ATENDIMENTO)

    @action(detail=True, methods=['post'])
    def marcar_concluida(self, request, pk=None):
        return self._transicionar(request, StatusAgendamento.CONCLUIDO)

    @action(detail=True, methods=['post'])
    def registrar_falta(self, request, pk=None):
        return self._transicionar(request, StatusAgendamento.FALTOU)

    @action(detail=True, methods=['post'])
    def marcar_atraso(self, request, pk=None):
        return self._transicionar(request, StatusAgendamento.ATRASADO)
