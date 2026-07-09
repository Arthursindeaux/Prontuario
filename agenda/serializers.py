from rest_framework import serializers

from accounts.permissions import (
    is_medico,
    is_secretaria,
    medico_ids_da_secretaria,
)
from .models import Agendamento


class AgendamentoSerializer(serializers.ModelSerializer):
    # Encaixe: exposto somente-leitura (regra de negócio, não input).
    compartilhado = serializers.ReadOnlyField()

    class Meta:
        model = Agendamento
        fields = '__all__'
        read_only_fields = ('criado_em', 'atualizado_em')
        # 'medico' é derivado do médico logado; para a secretária é validado
        # contra o vínculo. A regra real está em validate().
        extra_kwargs = {'medico': {'required': False}}

    def validate(self, attrs):
        user = self.context['request'].user

        # Update: o dono NUNCA muda por esta rota. Valida transição de status.
        if self.instance is not None:
            attrs.pop('medico', None)
            self._validar_transicao(attrs)
            return attrs

        # Create:
        if is_medico(user):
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

        self._validar_paciente(attrs)
        return attrs

    def _validar_paciente(self, attrs):
        """Coerência de isolamento: o paciente agendado tem de pertencer ao
        mesmo médico dono do agendamento."""
        paciente = attrs.get('paciente')
        medico = attrs.get('medico')
        if paciente and medico and paciente.medico_id != medico.id:
            raise serializers.ValidationError(
                {'paciente': 'Paciente não pertence a este médico.'}
            )

    def _validar_transicao(self, attrs):
        novo = attrs.get('status')
        if novo is None or novo == self.instance.status:
            return
        if not self.instance.pode_transicionar_para(novo):
            raise serializers.ValidationError(
                {
                    'status': (
                        f'Transição inválida de {self.instance.status} '
                        f'para {novo}.'
                    )
                }
            )
