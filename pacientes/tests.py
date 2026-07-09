from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User, Medico, SecretariaMedico
from .models import Paciente


def criar_medico(username, pin):
    user = User.objects.create_user(
        username, password='x', papel=User.Papel.MEDICO, nome_completo=username
    )
    return user, Medico.objects.create(user=user, pin=pin)


class PacienteIsolamentoTests(APITestCase):
    """Isolamento do dado ADMINISTRATIVO."""

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.user_b, self.medico_b = criar_medico('dr_b', '222222')

        self.pac_a = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente do A'
        )
        self.pac_b = Paciente.objects.create(
            medico=self.medico_b, nome_completo='Paciente do B'
        )

        # Secretária vinculada só ao médico A.
        self.sec_vinculada = User.objects.create_user(
            'sec_vinc', password='x', papel=User.Papel.SECRETARIA
        )
        SecretariaMedico.objects.create(
            secretaria=self.sec_vinculada, medico=self.medico_a
        )

        # Secretária sem nenhum vínculo.
        self.sec_solta = User.objects.create_user(
            'sec_solta', password='x', papel=User.Papel.SECRETARIA
        )

    def test_medico_nao_ve_paciente_de_outro_medico(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('paciente-list'))
        ids = [p['id'] for p in resp.data]
        self.assertIn(self.pac_a.id, ids)
        self.assertNotIn(self.pac_b.id, ids)
        # Acesso direto ao paciente de B cai fora do queryset -> 404.
        detalhe = self.client.get(
            reverse('paciente-detail', args=[self.pac_b.id])
        )
        self.assertEqual(detalhe.status_code, 404)

    def test_secretaria_vinculada_ve_administrativo_do_seu_medico(self):
        self.client.force_authenticate(self.sec_vinculada)
        resp = self.client.get(reverse('paciente-list'))
        ids = [p['id'] for p in resp.data]
        self.assertIn(self.pac_a.id, ids)
        self.assertNotIn(self.pac_b.id, ids)

    def test_secretaria_nao_vinculada_nao_ve_nada(self):
        self.client.force_authenticate(self.sec_solta)
        resp = self.client.get(reverse('paciente-list'))
        self.assertEqual(list(resp.data), [])

    def test_medico_cria_paciente_como_dono_automatico(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('paciente-list'), {'nome_completo': 'Novo do A'}
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['medico'], self.medico_a.id)

    def test_medico_nao_consegue_criar_no_nome_de_outro(self):
        # Mesmo mandando medico=B no payload, o servidor força o dono = A.
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('paciente-list'),
            {'nome_completo': 'Tentativa', 'medico': self.medico_b.id},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['medico'], self.medico_a.id)

    def test_secretaria_cria_para_medico_vinculado(self):
        self.client.force_authenticate(self.sec_vinculada)
        resp = self.client.post(
            reverse('paciente-list'),
            {'nome_completo': 'Cadastro recepção', 'medico': self.medico_a.id},
        )
        self.assertEqual(resp.status_code, 201)

    def test_secretaria_nao_cria_para_medico_nao_vinculado(self):
        self.client.force_authenticate(self.sec_vinculada)
        resp = self.client.post(
            reverse('paciente-list'),
            {'nome_completo': 'Proibido', 'medico': self.medico_b.id},
        )
        self.assertEqual(resp.status_code, 400)
