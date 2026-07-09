from rest_framework import viewsets

from accounts.permissions import IsMedicoDono, is_medico
from .models import Documento
from .serializers import DocumentoSerializer


class DocumentoViewSet(viewsets.ModelViewSet):
    """CRUD de documentos (dado CLÍNICO). SÓ o médico dono — secretária nunca
    chega aqui (IsMedicoDono barra com 403; o queryset abaixo é vazio de
    qualquer forma). Fail closed."""

    serializer_class = DocumentoSerializer
    permission_classes = [IsMedicoDono]

    def get_queryset(self):
        user = self.request.user
        if is_medico(user):
            return Documento.objects.filter(medico=user.medico)
        # Secretária ou qualquer outro papel: nada, sem rota de acesso.
        return Documento.objects.none()
