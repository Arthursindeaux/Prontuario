"""Views de provisionamento e vínculo (passo 2).

NÃO seguem o padrão CRUD-isolado-por-dono dos outros apps. São ações
pontuais de auto-serviço:
  - registro: público (AllowAny);
  - meu-pin: o médico vê o PIN que é dele;
  - vincular-medico: a secretária se vincula digitando o PIN.
A trava é por PAPEL (permissions IsMedico/IsSecretaria), não por queryset.
"""
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Medico, SecretariaMedico, User
from .permissions import IsMedico, IsSecretaria
from .serializers import (
    EmailTokenObtainPairSerializer,
    RegistroSerializer,
    VincularMedicoSerializer,
)


class EmailTokenObtainPairView(TokenObtainPairView):
    """POST /api/token/ — login por e-mail ({ email, password })."""

    serializer_class = EmailTokenObtainPairSerializer


class MeView(APIView):
    """GET /api/me/ — dados do usuário logado.

    Traduz o papel do domínio (MEDICO/SECRETARIA) para os valores que o
    frontend consome no switch de navegação: "doctor" / "secretary".
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        role = 'doctor' if user.papel == User.Papel.MEDICO else 'secretary'
        return Response({
            'id': user.id,
            'name': user.nome_completo or user.username,
            'email': user.email,
            'role': role,
        })


def _dados_publicos_medico(medico):
    """Dados do médico expostos SEM o PIN (para o vínculo da secretária)."""
    return {
        'id': medico.id,
        'nome_completo': medico.user.nome_completo,
        'email': medico.user.email,
    }


class RegistroView(APIView):
    """POST /api/registro/ — cadastro público. Conta nasce ativa."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        data = {
            'id': user.id,
            'nome_completo': user.nome_completo,
            'email': user.email,
            'papel': user.papel,
        }
        # O médico que acabou de se cadastrar é o dono; pode ver o próprio PIN.
        if hasattr(user, 'medico'):
            data['pin'] = user.medico.pin

        return Response(data, status=status.HTTP_201_CREATED)


class MeuPinView(APIView):
    """GET /api/meu-pin/ — o médico logado vê o PIN que é dele.
    Não é listar PINs: é 'ver o que é meu'. Secretária → 403 (IsMedico)."""

    permission_classes = [IsMedico]

    def get(self, request):
        return Response({'pin': request.user.medico.pin})


class VincularMedicoView(APIView):
    """POST /api/vincular-medico/ — secretária se vincula por PIN.
    Médico → 403 (IsSecretaria). Idempotente: repetir não duplica o vínculo."""

    permission_classes = [IsSecretaria]

    def post(self, request):
        serializer = VincularMedicoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pin = serializer.validated_data['pin']

        try:
            medico = Medico.objects.get(pin=pin)
        except Medico.DoesNotExist:
            return Response(
                {'pin': 'PIN inválido.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _, criado = SecretariaMedico.objects.get_or_create(
            secretaria=request.user, medico=medico
        )

        return Response(
            {'medico': _dados_publicos_medico(medico)},
            status=(
                status.HTTP_201_CREATED if criado else status.HTTP_200_OK
            ),
        )
