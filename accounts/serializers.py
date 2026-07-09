"""Serializers de auto-serviço do accounts.

Diferente dos outros apps, aqui NÃO há isolamento por dono: cadastro é
público e as ações de PIN/vínculo são o próprio usuário agindo por conta
própria. A regra de papel vive nas permissions das views.
"""
import random
import re

from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import User, Medico, SecretariaMedico


def gerar_medico_com_pin(user):
    """Cria o Medico do `user` gerando um PIN único de 6 dígitos.

    O PIN é GERADO pelo sistema (não escolhido). Em caso de colisão com a
    constraint unique, tenta novamente. Cada tentativa roda em seu próprio
    savepoint para que um IntegrityError não invalide a transação externa.
    """
    for _ in range(20):
        pin = f"{random.randint(0, 999999):06d}"
        try:
            with transaction.atomic():
                return Medico.objects.create(user=user, pin=pin)
        except IntegrityError:
            continue
    raise RuntimeError('Não foi possível gerar um PIN único para o médico.')


class RegistroSerializer(serializers.Serializer):
    """Cadastro público. Cria User (+ Medico com PIN, se papel MEDICO).

    Todos os campos entram opcionais no nível de campo para que a mensagem
    'Preencha todos os campos' governe o vazio — em vez de erros soltos
    campo a campo. As demais regras (senhas, tamanho, e-mail duplicado)
    rodam em validate() na ordem da spec.
    """

    nome_completo = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    senha = serializers.CharField(
        required=False, allow_blank=True, write_only=True
    )
    confirmacao_senha = serializers.CharField(
        required=False, allow_blank=True, write_only=True
    )
    papel = serializers.ChoiceField(
        choices=User.Papel.choices, required=False, allow_blank=True
    )

    def validate(self, attrs):
        nome_completo = attrs.get('nome_completo', '')
        email = attrs.get('email', '')
        senha = attrs.get('senha', '')
        confirmacao_senha = attrs.get('confirmacao_senha', '')
        papel = attrs.get('papel', '')

        if not all([nome_completo, email, senha, confirmacao_senha, papel]):
            raise serializers.ValidationError('Preencha todos os campos.')

        if senha != confirmacao_senha:
            raise serializers.ValidationError('As senhas não coincidem.')

        if len(senha) < 6:
            raise serializers.ValidationError(
                'A senha deve ter no mínimo 6 caracteres.'
            )

        # username == email: mantém o esquema de username do projeto e faz a
        # unicidade do e-mail cair na constraint que já existe.
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError('Este e-mail já está cadastrado.')

        return attrs

    def create(self, validated_data):
        email = validated_data['email']
        with transaction.atomic():
            user = User(
                username=email,
                email=email,
                nome_completo=validated_data['nome_completo'],
                papel=validated_data['papel'],
            )
            user.set_password(validated_data['senha'])
            user.save()

            if user.papel == User.Papel.MEDICO:
                gerar_medico_com_pin(user)

        return user


class VincularMedicoSerializer(serializers.Serializer):
    """Valida o PIN digitado pela secretária. O vínculo em si é criado na
    view (que conhece o request.user)."""

    pin = serializers.CharField()

    def validate_pin(self, value):
        if not re.fullmatch(r'\d{6}', value or ''):
            raise serializers.ValidationError('O PIN deve ter 6 dígitos.')
        return value
