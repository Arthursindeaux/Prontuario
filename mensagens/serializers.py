from rest_framework import serializers

from accounts.permissions import existe_vinculo
from .models import Mensagem


class MensagemSerializer(serializers.ModelSerializer):
    # O remetente NUNCA vem do cliente: é sempre o request.user, injetado no
    # create(). Exposto só-leitura para o front saber quem enviou.
    remetente = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Mensagem
        fields = ('id', 'remetente', 'destinatario', 'conteudo', 'lida',
                  'criado_em')
        read_only_fields = ('lida', 'criado_em')

    def validate_destinatario(self, destinatario):
        """Só há mensagem entre médico e secretária VINCULADOS. Sem vínculo
        (ou papel/par inválido) → rejeita."""
        user = self.context['request'].user
        if destinatario == user:
            raise serializers.ValidationError(
                'Você não pode enviar mensagem para si mesmo.'
            )
        if not existe_vinculo(user, destinatario):
            raise serializers.ValidationError(
                'Não existe vínculo com este destinatário.'
            )
        return destinatario

    def create(self, validated_data):
        validated_data['remetente'] = self.context['request'].user
        return super().create(validated_data)
