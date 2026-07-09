from django.db.models import Q
from rest_framework import viewsets, status as http_status
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import existe_vinculo
from .models import Mensagem
from .permissions import IsParticipante
from .serializers import MensagemSerializer


class MensagemViewSet(viewsets.ModelViewSet):
    """Conversa médico ↔ secretária vinculada.

    Isolamento: o queryset traz só mensagens em que o request.user é
    remetente OU destinatário — nunca conversa de terceiros (fail closed).
    O polling do front é apenas GET periódico em `conversa/<id>/` ou na lista;
    não exige nada de especial no back.
    """

    serializer_class = MensagemSerializer
    permission_classes = [IsParticipante]

    def get_queryset(self):
        user = self.request.user
        return Mensagem.objects.filter(
            Q(remetente=user) | Q(destinatario=user)
        )

    def _outro_participante(self, user_id):
        """Resolve o outro user e exige vínculo com o request.user.
        Sem vínculo → 400 (mesma semântica do serializer)."""
        outro = get_object_or_404(User, pk=user_id)
        if not existe_vinculo(self.request.user, outro):
            return None, Response(
                {'detail': 'Não existe vínculo com este usuário.'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )
        return outro, None

    @action(detail=False, methods=['get'],
            url_path='conversa/(?P<user_id>[^/.]+)')
    def conversa(self, request, user_id=None):
        """Todas as mensagens trocadas entre o request.user e user_id, em
        ordem cronológica (Meta.ordering)."""
        outro, erro = self._outro_participante(user_id)
        if erro is not None:
            return erro
        user = request.user
        mensagens = self.get_queryset().filter(
            Q(remetente=outro) | Q(destinatario=outro)
        )
        serializer = self.get_serializer(mensagens, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='marcar-lidas')
    def marcar_lidas(self, request):
        """Marca lida=True todas as mensagens RECEBIDAS pelo request.user
        vindas do participante informado. As enviadas por mim não mudam."""
        outro, erro = self._outro_participante(request.data.get('participante'))
        if erro is not None:
            return erro
        atualizadas = Mensagem.objects.filter(
            remetente=outro, destinatario=request.user, lida=False
        ).update(lida=True)
        return Response({'marcadas': atualizadas})
