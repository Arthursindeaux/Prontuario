"""Permissões de isolamento do prontuário.

Duas camadas independentes protegem cada rota:
  1. get_queryset() nas views (barreira principal — nenhuma linha alheia
     é materializada).
  2. as permission classes abaixo (trava por objeto e, no caso clínico,
     barreira de papel antes mesmo do queryset).
"""
from rest_framework.permissions import BasePermission

from .models import User, SecretariaMedico


def is_medico(user):
    """True se o user é um médico COM perfil Medico vinculado.

    O hasattr é essencial: um User de papel MEDICO sem registro Medico
    (estado inconsistente) não pode ser tratado como dono de nada.
    """
    return (
        user.is_authenticated
        and user.papel == User.Papel.MEDICO
        and hasattr(user, 'medico')
    )


def is_secretaria(user):
    return user.is_authenticated and user.papel == User.Papel.SECRETARIA


def medico_ids_da_secretaria(user):
    """IDs dos médicos aos quais a secretária está vinculada."""
    return SecretariaMedico.objects.filter(
        secretaria=user
    ).values_list('medico_id', flat=True)


def existe_vinculo(user_a, user_b):
    """True se um dos users é médico e o outro é secretária vinculada a ele,
    em qualquer ordem.

    É a regra que autoriza uma conversa: médico não fala com médico,
    secretária não fala com secretária, e nem com médico ao qual não está
    vinculada. O par tem de ser exatamente (médico, secretária vinculada).
    """
    if is_medico(user_a) and is_secretaria(user_b):
        medico, secretaria = user_a, user_b
    elif is_secretaria(user_a) and is_medico(user_b):
        medico, secretaria = user_b, user_a
    else:
        return False
    return SecretariaMedico.objects.filter(
        secretaria=secretaria, medico=medico.medico
    ).exists()


class IsMedico(BasePermission):
    """Barreira de papel: só médico (com perfil Medico). Usada nas ações de
    auto-serviço que são 'do médico' — ver o próprio PIN. Secretária → 403."""

    def has_permission(self, request, view):
        return is_medico(request.user)


class IsSecretaria(BasePermission):
    """Barreira de papel: só secretária. Usada em vincular-medico.
    Médico → 403 (não faz sentido um médico se vincular a outro)."""

    def has_permission(self, request, view):
        return is_secretaria(request.user)


class IsMedicoOuSecretariaVinculada(BasePermission):
    """ADMINISTRATIVO: passa o médico dono OU a secretária vinculada ao dono.

    Usada nas rotas de Paciente. O objeto aqui é sempre um Paciente, cujo
    dono é obj.medico.
    """

    def has_permission(self, request, view):
        return is_medico(request.user) or is_secretaria(request.user)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if is_medico(user):
            return obj.medico_id == user.medico.id
        if is_secretaria(user):
            return obj.medico_id in set(medico_ids_da_secretaria(user))
        return False


def _dono_medico_id(obj):
    """ID do médico dono do registro clínico.

    Dois formatos convivem no app clínico:
      - FK 'medico' direta (Documento, ExameModelo, PedidoExame);
      - dono alcançado por paciente.medico (DadosClinicos, Consulta), que não
        têm FK medico própria.
    Preferimos a FK direta quando existe; senão, caímos no paciente.
    """
    medico_id = getattr(obj, 'medico_id', None)
    if medico_id is not None:
        return medico_id
    return obj.paciente.medico_id


class IsMedicoDono(BasePermission):
    """CLÍNICO: só o médico dono. Secretária é barrada SEMPRE (mesmo vinculada).

    has_permission já derruba a secretária com 403 antes do queryset rodar.
    O objeto é qualquer registro clínico, cujo dono é resolvido por
    _dono_medico_id (FK medico direta ou via paciente.medico).
    """

    def has_permission(self, request, view):
        return is_medico(request.user)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not is_medico(user):
            return False
        return _dono_medico_id(obj) == user.medico.id
