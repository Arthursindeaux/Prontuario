from rest_framework import serializers

from accounts.permissions import (
    is_medico,
    is_secretaria,
    medico_ids_da_secretaria,
)
from .models import Paciente


class PacienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paciente
        fields = '__all__'
        read_only_fields = ('criado_em', 'atualizado_em')
        # 'medico' não é obrigatório no payload: para o médico logado ele é
        # derivado do próprio user. A regra real está em validate().
        extra_kwargs = {'medico': {'required': False}}

    def validate(self, attrs):
        user = self.context['request'].user

        # Update: o dono NUNCA muda por esta rota. Ignora qualquer 'medico'
        # enviado num PUT/PATCH.
        if self.instance is not None:
            attrs.pop('medico', None)
            return attrs

        # Create:
        if is_medico(user):
            # Dono é sempre o próprio médico; input do cliente é ignorado.
            attrs['medico'] = user.medico
        elif is_secretaria(user):
            medico = attrs.get('medico')
            if medico is None:
                raise serializers.ValidationError(
                    {'medico': 'Informe o médico responsável.'}
                )
            if medico.id not in set(medico_ids_da_secretaria(user)):
                raise serializers.ValidationError(
                    {'medico': 'Você não tem vínculo com este médico.'}
                )
        else:
            raise serializers.ValidationError('Papel não autorizado.')

        return attrs
