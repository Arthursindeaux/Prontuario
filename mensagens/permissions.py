"""Permissão de mensagens.

Diferente dos outros apps, não há "dono": a barreira é ser participante da
mensagem. A trava de vínculo (médico ↔ secretária) mora no serializer e nas
actions; aqui garantimos apenas papel válido e participação no objeto.
"""
from rest_framework.permissions import BasePermission

from accounts.permissions import is_medico, is_secretaria


class IsParticipante(BasePermission):
    """Passa qualquer médico ou secretária autenticado; por objeto, só quem
    é remetente OU destinatário da mensagem. Terceiro → barrado (fail closed).
    """

    def has_permission(self, request, view):
        user = request.user
        return is_medico(user) or is_secretaria(user)

    def has_object_permission(self, request, view, obj):
        user = request.user
        return obj.remetente_id == user.id or obj.destinatario_id == user.id
