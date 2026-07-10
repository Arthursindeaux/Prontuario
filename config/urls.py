"""URL configuration for config project."""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from pacientes.views import PacienteViewSet
from clinico.views import (
    DadosClinicosViewSet,
    ConsultaViewSet,
    ExameModeloViewSet,
    PedidoExameViewSet,
)
from agenda.views import AgendamentoViewSet
from documentos.views import DocumentoViewSet
from mensagens.views import MensagemViewSet
from accounts.views import (
    EmailTokenObtainPairView,
    MeView,
    RegistroView,
    MeuPinView,
    VincularMedicoView,
)

# basename é obrigatório: os ViewSets definem get_queryset() dinâmico e não
# expõem o atributo .queryset de onde o router inferiria o nome.
router = DefaultRouter()
router.register('pacientes', PacienteViewSet, basename='paciente')
router.register('dados-clinicos', DadosClinicosViewSet, basename='dadosclinicos')
router.register('consultas', ConsultaViewSet, basename='consulta')
router.register('exames-modelo', ExameModeloViewSet, basename='examemodelo')
router.register('pedidos-exame', PedidoExameViewSet, basename='pedidoexame')
router.register('agendamentos', AgendamentoViewSet, basename='agendamento')
router.register('documentos', DocumentoViewSet, basename='documento')
router.register('mensagens', MensagemViewSet, basename='mensagem')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path(
        'api/token/',
        EmailTokenObtainPairView.as_view(),
        name='token_obtain_pair',
    ),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/me/', MeView.as_view(), name='me'),

    # Provisionamento e vínculo por PIN (auto-serviço, sem CRUD/router).
    path('api/registro/', RegistroView.as_view(), name='registro'),
    path('api/meu-pin/', MeuPinView.as_view(), name='meu-pin'),
    path(
        'api/vincular-medico/',
        VincularMedicoView.as_view(),
        name='vincular-medico',
    ),
]
