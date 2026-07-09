from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User, Medico, SecretariaMedico
from pacientes.models import Paciente
from .models import DadosClinicos, Consulta, ExameModelo, PedidoExame


def criar_medico(username, pin):
    user = User.objects.create_user(
        username, password='x', papel=User.Papel.MEDICO, nome_completo=username
    )
    return user, Medico.objects.create(user=user, pin=pin)


class ClinicoIsolamentoTests(APITestCase):
    """Isolamento do dado CLÍNICO — a barreira mais crítica."""

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.user_b, self.medico_b = criar_medico('dr_b', '222222')

        self.pac_a = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente do A'
        )
        self.pac_b = Paciente.objects.create(
            medico=self.medico_b, nome_completo='Paciente do B'
        )
        self.dc_a = DadosClinicos.objects.create(
            paciente=self.pac_a, comorbidades='HAS'
        )
        self.dc_b = DadosClinicos.objects.create(
            paciente=self.pac_b, comorbidades='DM'
        )
        self.cons_a = Consulta.objects.create(
            paciente=self.pac_a, historia='consulta do A'
        )
        self.cons_b = Consulta.objects.create(
            paciente=self.pac_b, historia='consulta do B'
        )

        # Secretária VINCULADA ao médico A — ainda assim não pode ver clínico.
        self.sec = User.objects.create_user(
            'sec', password='x', papel=User.Papel.SECRETARIA
        )
        SecretariaMedico.objects.create(secretaria=self.sec, medico=self.medico_a)

    # --- médico x médico ---

    def test_medico_nao_ve_dados_clinicos_de_outro(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('dadosclinicos-list'))
        ids = [d['id'] for d in resp.data]
        self.assertIn(self.dc_a.id, ids)
        self.assertNotIn(self.dc_b.id, ids)
        detalhe = self.client.get(
            reverse('dadosclinicos-detail', args=[self.dc_b.id])
        )
        self.assertEqual(detalhe.status_code, 404)

    def test_medico_ve_suas_consultas_e_nao_as_de_outro(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('consulta-list'))
        ids = [c['id'] for c in resp.data]
        self.assertIn(self.cons_a.id, ids)
        self.assertNotIn(self.cons_b.id, ids)

    def test_medico_nao_anexa_clinico_a_paciente_alheio(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('consulta-list'),
            {'paciente': self.pac_b.id, 'historia': 'invasao'},
        )
        self.assertEqual(resp.status_code, 400)

    # --- secretária sempre barrada no clínico (mesmo vinculada) ---

    def test_secretaria_barrada_em_dados_clinicos(self):
        self.client.force_authenticate(self.sec)
        self.assertEqual(
            self.client.get(reverse('dadosclinicos-list')).status_code, 403
        )
        # nem o do "seu" médico A ela alcança
        self.assertEqual(
            self.client.get(
                reverse('dadosclinicos-detail', args=[self.dc_a.id])
            ).status_code,
            403,
        )

    def test_secretaria_barrada_em_consultas(self):
        self.client.force_authenticate(self.sec)
        self.assertEqual(
            self.client.get(reverse('consulta-list')).status_code, 403
        )
        self.assertEqual(
            self.client.get(
                reverse('consulta-detail', args=[self.cons_a.id])
            ).status_code,
            403,
        )

    def test_secretaria_nao_cria_dado_clinico(self):
        self.client.force_authenticate(self.sec)
        resp = self.client.post(
            reverse('consulta-list'),
            {'paciente': self.pac_a.id, 'historia': 'nao deveria'},
        )
        self.assertEqual(resp.status_code, 403)


class ExameIsolamentoTests(APITestCase):
    """Isolamento dos exames (ExameModelo + PedidoExame) — dado CLÍNICO."""

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.user_b, self.medico_b = criar_medico('dr_b', '222222')

        self.pac_a = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente do A'
        )
        self.pac_b = Paciente.objects.create(
            medico=self.medico_b, nome_completo='Paciente do B'
        )

        self.modelo_a = ExameModelo.objects.create(
            medico=self.medico_a, nome='Hemograma A', conteudo='padrao A'
        )
        self.modelo_b = ExameModelo.objects.create(
            medico=self.medico_b, nome='Hemograma B', conteudo='padrao B'
        )
        self.pedido_a = PedidoExame.objects.create(
            medico=self.medico_a, paciente=self.pac_a, conteudo='pedido do A'
        )
        self.pedido_b = PedidoExame.objects.create(
            medico=self.medico_b, paciente=self.pac_b, conteudo='pedido do B'
        )

        # Secretária VINCULADA ao médico A — ainda assim barrada no clínico.
        self.sec = User.objects.create_user(
            'sec', password='x', papel=User.Papel.SECRETARIA
        )
        SecretariaMedico.objects.create(secretaria=self.sec, medico=self.medico_a)

    # --- médico dono vê/cria o que é seu ---

    def test_medico_ve_seus_modelos_e_nao_os_de_outro(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('examemodelo-list'))
        ids = [m['id'] for m in resp.data]
        self.assertIn(self.modelo_a.id, ids)
        self.assertNotIn(self.modelo_b.id, ids)

    def test_medico_ve_seus_pedidos_e_nao_os_de_outro(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('pedidoexame-list'))
        ids = [p['id'] for p in resp.data]
        self.assertIn(self.pedido_a.id, ids)
        self.assertNotIn(self.pedido_b.id, ids)

    def test_medico_cria_modelo_com_dono_automatico(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('examemodelo-list'),
            {'nome': 'Novo modelo', 'conteudo': 'texto'},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['medico'], self.medico_a.id)

    def test_medico_cria_pedido_a_partir_do_seu_modelo(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('pedidoexame-list'),
            {
                'paciente': self.pac_a.id,
                'conteudo': 'do modelo',
                'modelo_origem': self.modelo_a.id,
            },
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['medico'], self.medico_a.id)

    # --- médico NÃO dono não alcança o do outro ---

    def test_medico_nao_ve_modelo_de_outro_no_detalhe(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(
            reverse('examemodelo-detail', args=[self.modelo_b.id])
        )
        self.assertEqual(resp.status_code, 404)

    def test_medico_nao_ve_pedido_de_outro_no_detalhe(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(
            reverse('pedidoexame-detail', args=[self.pedido_b.id])
        )
        self.assertEqual(resp.status_code, 404)

    # --- coerência de isolamento na criação de pedido ---

    def test_pedido_com_paciente_de_outro_medico_400(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('pedidoexame-list'),
            {'paciente': self.pac_b.id, 'conteudo': 'invasao'},
        )
        self.assertEqual(resp.status_code, 400)

    def test_pedido_com_modelo_de_outro_medico_400(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('pedidoexame-list'),
            {
                'paciente': self.pac_a.id,
                'conteudo': 'coerencia',
                'modelo_origem': self.modelo_b.id,
            },
        )
        self.assertEqual(resp.status_code, 400)

    # --- secretária sempre barrada no clínico (mesmo vinculada) ---

    def test_secretaria_barrada_em_modelos(self):
        self.client.force_authenticate(self.sec)
        self.assertEqual(
            self.client.get(reverse('examemodelo-list')).status_code, 403
        )
        self.assertEqual(
            self.client.get(
                reverse('examemodelo-detail', args=[self.modelo_a.id])
            ).status_code,
            403,
        )

    def test_secretaria_barrada_em_pedidos(self):
        self.client.force_authenticate(self.sec)
        self.assertEqual(
            self.client.get(reverse('pedidoexame-list')).status_code, 403
        )
        self.assertEqual(
            self.client.get(
                reverse('pedidoexame-detail', args=[self.pedido_a.id])
            ).status_code,
            403,
        )
