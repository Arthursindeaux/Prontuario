from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User, Medico, SecretariaMedico
from pacientes.models import Paciente
from .models import Agendamento


def criar_medico(username, pin):
    user = User.objects.create_user(
        username, password='x', papel=User.Papel.MEDICO, nome_completo=username
    )
    return user, Medico.objects.create(user=user, pin=pin)


class AgendaIsolamentoTests(APITestCase):
    """Isolamento do dado ADMINISTRATIVO da agenda.

    Diferença-chave vs clinico: a secretária VINCULADA VÊ a agenda do médico.
    """

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.user_b, self.medico_b = criar_medico('dr_b', '222222')

        self.pac_a = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente do A'
        )
        self.pac_b = Paciente.objects.create(
            medico=self.medico_b, nome_completo='Paciente do B'
        )

        agora = timezone.now()
        self.ag_a = Agendamento.objects.create(
            medico=self.medico_a,
            paciente=self.pac_a,
            data_hora=agora,
            tipo=Agendamento.Tipo.PRIMEIRA_CONSULTA,
        )
        self.ag_b = Agendamento.objects.create(
            medico=self.medico_b,
            paciente=self.pac_b,
            data_hora=agora,
            tipo=Agendamento.Tipo.RETORNO,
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

    def test_medico_so_ve_seus_agendamentos(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('agendamento-list'))
        ids = [a['id'] for a in resp.data]
        self.assertIn(self.ag_a.id, ids)
        self.assertNotIn(self.ag_b.id, ids)
        # Acesso direto ao agendamento de B cai fora do queryset -> 404.
        detalhe = self.client.get(
            reverse('agendamento-detail', args=[self.ag_b.id])
        )
        self.assertEqual(detalhe.status_code, 404)

    def test_secretaria_vinculada_ve_agenda_do_seu_medico(self):
        # ESTA é a diferença vs clinico: acesso administrativo é PERMITIDO.
        self.client.force_authenticate(self.sec_vinculada)
        resp = self.client.get(reverse('agendamento-list'))
        ids = [a['id'] for a in resp.data]
        self.assertIn(self.ag_a.id, ids)
        self.assertNotIn(self.ag_b.id, ids)

    def test_secretaria_nao_vinculada_nao_ve_nada(self):
        self.client.force_authenticate(self.sec_solta)
        resp = self.client.get(reverse('agendamento-list'))
        self.assertEqual(list(resp.data), [])
        # E não alcança um agendamento específico.
        detalhe = self.client.get(
            reverse('agendamento-detail', args=[self.ag_a.id])
        )
        self.assertIn(detalhe.status_code, (403, 404))

    def test_medico_cria_como_dono_automatico(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('agendamento-list'),
            {
                'paciente': self.pac_a.id,
                'data_hora': timezone.now().isoformat(),
                'tipo': Agendamento.Tipo.RETORNO,
            },
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['medico'], self.medico_a.id)

    def test_secretaria_vinculada_cria_para_seu_medico(self):
        self.client.force_authenticate(self.sec_vinculada)
        resp = self.client.post(
            reverse('agendamento-list'),
            {
                'medico': self.medico_a.id,
                'paciente': self.pac_a.id,
                'data_hora': timezone.now().isoformat(),
                'tipo': Agendamento.Tipo.RETORNO,
            },
        )
        self.assertEqual(resp.status_code, 201)

    def test_secretaria_nao_cria_para_medico_nao_vinculado(self):
        self.client.force_authenticate(self.sec_vinculada)
        resp = self.client.post(
            reverse('agendamento-list'),
            {
                'medico': self.medico_b.id,
                'paciente': self.pac_b.id,
                'data_hora': timezone.now().isoformat(),
                'tipo': Agendamento.Tipo.RETORNO,
            },
        )
        self.assertEqual(resp.status_code, 400)


class AgendaEncaixeTests(APITestCase):
    """Double-booking: dois agendamentos no mesmo horário coexistem."""

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.pac_1 = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente 1'
        )
        self.pac_2 = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente 2'
        )

    def test_double_booking_coexiste_e_marca_compartilhado(self):
        horario = timezone.now()
        ag1 = Agendamento.objects.create(
            medico=self.medico_a,
            paciente=self.pac_1,
            data_hora=horario,
            tipo=Agendamento.Tipo.RETORNO,
        )
        ag2 = Agendamento.objects.create(
            medico=self.medico_a,
            paciente=self.pac_2,
            data_hora=horario,
            tipo=Agendamento.Tipo.RETORNO,
        )
        # Ambos existem (sem unique constraint no horário).
        self.assertEqual(Agendamento.objects.count(), 2)
        # E ambos se enxergam como compartilhados.
        self.assertTrue(ag1.compartilhado)
        self.assertTrue(ag2.compartilhado)

    def test_agendamento_solitario_nao_e_compartilhado(self):
        ag = Agendamento.objects.create(
            medico=self.medico_a,
            paciente=self.pac_1,
            data_hora=timezone.now(),
            tipo=Agendamento.Tipo.RETORNO,
        )
        self.assertFalse(ag.compartilhado)


class AgendaTransicaoStatusTests(APITestCase):
    """Fluxo de status: transições válidas via @action, inválidas barradas."""

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.pac = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente'
        )
        self.ag = Agendamento.objects.create(
            medico=self.medico_a,
            paciente=self.pac,
            data_hora=timezone.now(),
            tipo=Agendamento.Tipo.PRIMEIRA_CONSULTA,
        )
        self.client.force_authenticate(self.user_a)

    def test_fluxo_feliz_ate_concluido(self):
        resp = self.client.post(
            reverse('agendamento-marcar-chegada', args=[self.ag.id])
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['status'], Agendamento.Status.CHEGOU)

        resp = self.client.post(
            reverse('agendamento-iniciar-atendimento', args=[self.ag.id])
        )
        self.assertEqual(resp.data['status'], Agendamento.Status.EM_ATENDIMENTO)

        resp = self.client.post(
            reverse('agendamento-marcar-concluida', args=[self.ag.id])
        )
        self.assertEqual(resp.data['status'], Agendamento.Status.CONCLUIDO)

    def test_transicao_invalida_barrada(self):
        # AGENDADO → CONCLUIDO não é permitido (tem de passar pelo fluxo).
        resp = self.client.post(
            reverse('agendamento-marcar-concluida', args=[self.ag.id])
        )
        self.assertEqual(resp.status_code, 400)
        self.ag.refresh_from_db()
        self.assertEqual(self.ag.status, Agendamento.Status.AGENDADO)
