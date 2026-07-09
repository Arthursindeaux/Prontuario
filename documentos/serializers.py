from rest_framework import serializers

from accounts.permissions import is_medico
from .models import Documento


class DocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Documento
        fields = '__all__'
        read_only_fields = ('criado_em', 'atualizado_em')
        # 'medico' é sempre o médico logado; input do cliente é ignorado.
        extra_kwargs = {'medico': {'required': False}}

    def validate_paciente(self, paciente):
        """Coerência de isolamento: o médico só anexa documento a paciente seu.
        IsMedicoDono já garante que só médico chega aqui; isto impede anexar
        a um paciente de OUTRO médico (a FK é escolhida pelo cliente)."""
        user = self.context['request'].user
        if not is_medico(user) or paciente.medico_id != user.medico.id:
            raise serializers.ValidationError(
                'Este paciente não pertence a você.'
            )
        return paciente

    def validate(self, attrs):
        # Update: dono e paciente NUNCA mudam por esta rota.
        if self.instance is not None:
            attrs.pop('medico', None)
            attrs.pop('paciente', None)
            return attrs
        # Create: dono é sempre o próprio médico logado.
        attrs['medico'] = self.context['request'].user.medico
        return attrs
