from rest_framework import serializers

from accounts.permissions import is_medico
from .models import DadosClinicos, Consulta, ExameModelo, PedidoExame


class _PacienteDoMedicoMixin:
    """Valida que o paciente informado pertence ao médico logado.

    A permission IsMedicoDono já garante que só médico chega aqui; esta
    validação impede que um médico anexe dado clínico ao paciente de OUTRO
    médico (o campo paciente é, afinal, uma FK que o cliente escolhe).
    """

    def validate_paciente(self, paciente):
        user = self.context['request'].user
        if not is_medico(user) or paciente.medico_id != user.medico.id:
            raise serializers.ValidationError(
                'Este paciente não pertence a você.'
            )
        return paciente

    def validate(self, attrs):
        # Em updates, o paciente vinculado não muda.
        if self.instance is not None:
            attrs.pop('paciente', None)
        return attrs


class DadosClinicosSerializer(_PacienteDoMedicoMixin, serializers.ModelSerializer):
    class Meta:
        model = DadosClinicos
        fields = '__all__'
        read_only_fields = ('atualizado_em',)


class ConsultaSerializer(_PacienteDoMedicoMixin, serializers.ModelSerializer):
    class Meta:
        model = Consulta
        fields = '__all__'
        read_only_fields = ('data',)


class ExameModeloSerializer(serializers.ModelSerializer):
    """Molde de exame do médico. Não tem paciente (é template), então não
    precisa de validate_paciente — só do dono automático."""

    class Meta:
        model = ExameModelo
        fields = '__all__'
        read_only_fields = ('criado_em', 'atualizado_em')
        # 'medico' é sempre o médico logado; input do cliente é ignorado.
        extra_kwargs = {'medico': {'required': False}}

    def validate(self, attrs):
        # Update: o dono NUNCA muda por esta rota.
        if self.instance is not None:
            attrs.pop('medico', None)
            return attrs
        # Create: dono é sempre o próprio médico logado.
        attrs['medico'] = self.context['request'].user.medico
        return attrs


class PedidoExameSerializer(serializers.ModelSerializer):
    """Pedido concreto atado a paciente. Valida coerência de isolamento tanto
    do paciente quanto do modelo_origem (ambos têm de ser do médico logado)."""

    class Meta:
        model = PedidoExame
        fields = '__all__'
        read_only_fields = ('criado_em', 'atualizado_em')
        # 'medico' é sempre o médico logado; input do cliente é ignorado.
        extra_kwargs = {'medico': {'required': False}}

    def validate_paciente(self, paciente):
        """Coerência de isolamento: pedido só para paciente do próprio médico."""
        user = self.context['request'].user
        if not is_medico(user) or paciente.medico_id != user.medico.id:
            raise serializers.ValidationError(
                'Este paciente não pertence a você.'
            )
        return paciente

    def validate_modelo_origem(self, modelo):
        """Se veio de um molde, ele tem de ser do MESMO médico (isolamento)."""
        if modelo is None:
            return modelo
        user = self.context['request'].user
        if not is_medico(user) or modelo.medico_id != user.medico.id:
            raise serializers.ValidationError(
                'Este modelo de exame não pertence a você.'
            )
        return modelo

    def validate(self, attrs):
        # Update: dono e paciente NUNCA mudam por esta rota.
        if self.instance is not None:
            attrs.pop('medico', None)
            attrs.pop('paciente', None)
            return attrs
        # Create: dono é sempre o próprio médico logado.
        attrs['medico'] = self.context['request'].user.medico
        return attrs
