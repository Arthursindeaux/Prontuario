from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User, Medico, SecretariaMedico


class RegistroTests(APITestCase):
    """Cadastro público (seção 1 da spec)."""

    def _payload(self, **over):
        # O corpo fala o vocabulário do frontend: role "doctor"/"secretary".
        base = {
            'nome_completo': 'Dra. Ana',
            'email': 'ana@exemplo.com',
            'senha': 'senha123',
            'confirmacao_senha': 'senha123',
            'role': 'doctor',
        }
        base.update(over)
        return base

    def test_cadastro_medico_cria_user_medico_e_pin(self):
        resp = self.client.post(reverse('registro'), self._payload())
        self.assertEqual(resp.status_code, 201)

        user = User.objects.get(email='ana@exemplo.com')
        self.assertEqual(user.papel, User.Papel.MEDICO)
        self.assertTrue(hasattr(user, 'medico'))
        self.assertEqual(len(user.medico.pin), 6)
        self.assertTrue(user.medico.pin.isdigit())
        # O dono recém-cadastrado recebe o próprio PIN na resposta.
        self.assertEqual(resp.data['pin'], user.medico.pin)
        self.assertNotIn('senha', resp.data)

    def test_pin_gerado_e_unico(self):
        self.client.post(reverse('registro'), self._payload())
        self.client.post(
            reverse('registro'),
            self._payload(email='outro@exemplo.com'),
        )
        pins = list(Medico.objects.values_list('pin', flat=True))
        self.assertEqual(len(pins), len(set(pins)))

    def test_cadastro_secretaria_sem_medico_nem_pin(self):
        resp = self.client.post(
            reverse('registro'),
            self._payload(email='sec@exemplo.com', role='secretary'),
        )
        self.assertEqual(resp.status_code, 201)
        user = User.objects.get(email='sec@exemplo.com')
        self.assertEqual(user.papel, User.Papel.SECRETARIA)
        self.assertFalse(hasattr(user, 'medico'))
        self.assertNotIn('pin', resp.data)

    def test_role_invalido_400(self):
        resp = self.client.post(
            reverse('registro'), self._payload(role='admin')
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(User.objects.filter(email='ana@exemplo.com').exists())

    def test_role_em_branco_400(self):
        resp = self.client.post(
            reverse('registro'), self._payload(role='')
        )
        self.assertEqual(resp.status_code, 400)

    def test_senhas_divergentes_400(self):
        resp = self.client.post(
            reverse('registro'),
            self._payload(confirmacao_senha='outra123'),
        )
        self.assertEqual(resp.status_code, 400)

    def test_senha_curta_400(self):
        resp = self.client.post(
            reverse('registro'),
            self._payload(senha='123', confirmacao_senha='123'),
        )
        self.assertEqual(resp.status_code, 400)

    def test_campo_vazio_400(self):
        resp = self.client.post(
            reverse('registro'), self._payload(nome_completo='')
        )
        self.assertEqual(resp.status_code, 400)

    def test_email_duplicado_400(self):
        self.client.post(reverse('registro'), self._payload())
        resp = self.client.post(reverse('registro'), self._payload())
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(User.objects.filter(email='ana@exemplo.com').count(), 1)

    def test_senha_gravada_com_hash(self):
        self.client.post(reverse('registro'), self._payload())
        user = User.objects.get(email='ana@exemplo.com')
        self.assertNotEqual(user.password, 'senha123')
        self.assertTrue(user.check_password('senha123'))


class LoginEMeTests(APITestCase):
    """Login por e-mail (A1) e GET /api/me/ (A2)."""

    def setUp(self):
        self.medico_user = User.objects.create_user(
            username='medico@exemplo.com',
            email='medico@exemplo.com',
            password='senha123',
            papel=User.Papel.MEDICO,
            nome_completo='Dr. Login',
        )
        Medico.objects.create(user=self.medico_user, pin='654321')
        self.secretaria = User.objects.create_user(
            username='sec@exemplo.com',
            email='sec@exemplo.com',
            password='senha123',
            papel=User.Papel.SECRETARIA,
            nome_completo='Sec. Login',
        )

    def test_login_por_email_devolve_tokens(self):
        resp = self.client.post(
            reverse('token_obtain_pair'),
            {'email': 'medico@exemplo.com', 'password': 'senha123'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('access', resp.data)
        self.assertIn('refresh', resp.data)

    def test_login_email_inexistente_401(self):
        resp = self.client.post(
            reverse('token_obtain_pair'),
            {'email': 'ninguem@exemplo.com', 'password': 'senha123'},
        )
        self.assertEqual(resp.status_code, 401)

    def test_login_senha_errada_401(self):
        resp = self.client.post(
            reverse('token_obtain_pair'),
            {'email': 'medico@exemplo.com', 'password': 'errada'},
        )
        self.assertEqual(resp.status_code, 401)

    def test_me_medico_mapeia_role_doctor(self):
        self.client.force_authenticate(self.medico_user)
        resp = self.client.get(reverse('me'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['role'], 'doctor')
        self.assertEqual(resp.data['name'], 'Dr. Login')
        self.assertEqual(resp.data['email'], 'medico@exemplo.com')
        self.assertEqual(resp.data['id'], self.medico_user.id)

    def test_me_secretaria_mapeia_role_secretary(self):
        self.client.force_authenticate(self.secretaria)
        resp = self.client.get(reverse('me'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['role'], 'secretary')

    def test_me_anonimo_401(self):
        resp = self.client.get(reverse('me'))
        self.assertEqual(resp.status_code, 401)


class MeuPinTests(APITestCase):
    """GET /api/meu-pin/ — ver o próprio PIN (seção 3)."""

    def setUp(self):
        self.medico_user = User.objects.create_user(
            'dr_a', password='x', papel=User.Papel.MEDICO, nome_completo='Dr A'
        )
        self.medico = Medico.objects.create(user=self.medico_user, pin='123456')
        self.secretaria = User.objects.create_user(
            'sec', password='x', papel=User.Papel.SECRETARIA
        )

    def test_medico_ve_o_proprio_pin(self):
        self.client.force_authenticate(self.medico_user)
        resp = self.client.get(reverse('meu-pin'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['pin'], '123456')

    def test_secretaria_nao_ve_pin_403(self):
        self.client.force_authenticate(self.secretaria)
        resp = self.client.get(reverse('meu-pin'))
        self.assertEqual(resp.status_code, 403)

    def test_anonimo_nao_ve_pin_401(self):
        resp = self.client.get(reverse('meu-pin'))
        self.assertEqual(resp.status_code, 401)


class VincularMedicoTests(APITestCase):
    """POST /api/vincular-medico/ — secretária se vincula por PIN (seção 3)."""

    def setUp(self):
        self.medico_user = User.objects.create_user(
            'dr_a', password='x', papel=User.Papel.MEDICO, nome_completo='Dr A'
        )
        self.medico = Medico.objects.create(user=self.medico_user, pin='123456')
        self.secretaria = User.objects.create_user(
            'sec', password='x', papel=User.Papel.SECRETARIA
        )

    def test_vincula_com_pin_valido(self):
        self.client.force_authenticate(self.secretaria)
        resp = self.client.post(
            reverse('vincular-medico'), {'pin': '123456'}
        )
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(
            SecretariaMedico.objects.filter(
                secretaria=self.secretaria, medico=self.medico
            ).exists()
        )
        # A resposta confirma o médico vinculado, sem vazar o PIN.
        self.assertEqual(resp.data['medico']['id'], self.medico.id)
        self.assertNotIn('pin', resp.data['medico'])

    def test_pin_invalido_400(self):
        self.client.force_authenticate(self.secretaria)
        resp = self.client.post(
            reverse('vincular-medico'), {'pin': '999999'}
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(
            SecretariaMedico.objects.filter(secretaria=self.secretaria).exists()
        )

    def test_pin_formato_errado_400(self):
        self.client.force_authenticate(self.secretaria)
        for pin in ['123', 'abcdef', '12345', '1234567']:
            resp = self.client.post(
                reverse('vincular-medico'), {'pin': pin}
            )
            self.assertEqual(resp.status_code, 400, pin)

    def test_medico_nao_pode_vincular_403(self):
        self.client.force_authenticate(self.medico_user)
        resp = self.client.post(
            reverse('vincular-medico'), {'pin': '123456'}
        )
        self.assertEqual(resp.status_code, 403)

    def test_vinculo_duplicado_nao_cria_dois(self):
        self.client.force_authenticate(self.secretaria)
        r1 = self.client.post(reverse('vincular-medico'), {'pin': '123456'})
        r2 = self.client.post(reverse('vincular-medico'), {'pin': '123456'})
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(
            SecretariaMedico.objects.filter(
                secretaria=self.secretaria, medico=self.medico
            ).count(),
            1,
        )


class FluxoPontaAPontaTests(APITestCase):
    """Integração: cadastra médico → pega PIN → cadastra secretária →
    vincula → confirma que ela passa a enxergar a agenda desse médico
    (reusando o get_queryset já existente de agenda)."""

    def test_fluxo_completo_libera_agenda(self):
        # 1) Médico se cadastra e recebe o PIN.
        resp_medico = self.client.post(
            reverse('registro'),
            {
                'nome_completo': 'Dr. Fluxo',
                'email': 'fluxo@exemplo.com',
                'senha': 'senha123',
                'confirmacao_senha': 'senha123',
                'role': 'doctor',
            },
        )
        self.assertEqual(resp_medico.status_code, 201)
        pin = resp_medico.data['pin']
        medico_user = User.objects.get(email='fluxo@exemplo.com')
        medico = medico_user.medico

        # Um paciente e um agendamento desse médico (para a agenda enxergar algo).
        from pacientes.models import Paciente
        from agenda.models import Agendamento, TipoAgendamento

        paciente = Paciente.objects.create(
            medico=medico, nome_completo='Paciente do Fluxo'
        )
        agendamento = Agendamento.objects.create(
            medico=medico,
            paciente=paciente,
            data_hora=timezone.now(),
            tipo=TipoAgendamento.PRIMEIRA_CONSULTA,
        )

        # 2) Secretária se cadastra.
        resp_sec = self.client.post(
            reverse('registro'),
            {
                'nome_completo': 'Sec. Fluxo',
                'email': 'secfluxo@exemplo.com',
                'senha': 'senha123',
                'confirmacao_senha': 'senha123',
                'role': 'secretary',
            },
        )
        self.assertEqual(resp_sec.status_code, 201)
        secretaria = User.objects.get(email='secfluxo@exemplo.com')

        # Antes de vincular, a secretária não enxerga a agenda.
        self.client.force_authenticate(secretaria)
        antes = self.client.get(reverse('agendamento-list'))
        self.assertEqual(list(antes.data), [])

        # 3) Secretária vincula com o PIN.
        resp_vinc = self.client.post(
            reverse('vincular-medico'), {'pin': pin}
        )
        self.assertEqual(resp_vinc.status_code, 201)

        # 4) Agora enxerga o agendamento do médico vinculado.
        depois = self.client.get(reverse('agendamento-list'))
        ids = [a['id'] for a in depois.data]
        self.assertIn(agendamento.id, ids)
