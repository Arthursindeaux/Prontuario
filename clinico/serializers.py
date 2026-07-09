from rest_framework import serializers

from accounts.permissions import is_medico
from .models import DadosClinicos, Consulta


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
