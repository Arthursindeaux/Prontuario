from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User, Medico, SecretariaMedico
from .models import Mensagem


def criar_medico(username, pin):
    user = User.objects.create_user(
        username, password='x', papel=User.Papel.MEDICO, nome_completo=username
    )
    return user, Medico.objects.create(user=user, pin=pin)


def criar_secretaria(username, *medicos):
    user = User.objects.create_user(
        username, password='x', papel=User.Papel.SECRETARIA
    )
    for medico in medicos:
        SecretariaMedico.objects.create(secretaria=user, medico=medico)
    return user


class MensagemTests(APITestCase):
    """Comunicação médico ↔ secretária vinculada. Filtro por participação,
    não por dono; trava de vínculo e fail closed para terceiros."""

    def setUp(self):
        self.user_med_a, self.medico_a = criar_medico('dr_a', '111111')
        self.user_med_b, self.medico_b = criar_medico('dr_b', '222222')

        # Secretária vinculada só ao médico A.
        self.sec_a = criar_secretaria('sec_a', self.medico_a)
        # Secretária sem vínculo nenhum.
        self.sec_solta = criar_secretaria('sec_solta')

    # --- envio / vínculo -------------------------------------------------

    def test_medico_e_secretaria_vinculados_trocam_mensagens(self):
        self.client.force_authenticate(self.user_med_a)
        resp = self.client.post(
            reverse('mensagem-list'),
            {'destinatario': self.sec_a.id, 'conteudo': 'Bom dia'},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['remetente'], self.user_med_a.id)

        # Aparece para os dois participantes.
        self.client.force_authenticate(self.sec_a)
        lista = self.client.get(reverse('mensagem-list'))
        ids = [m['id'] for m in lista.data]
        self.assertIn(resp.data['id'], ids)

        self.client.force_authenticate(self.user_med_a)
        lista = self.client.get(reverse('mensagem-list'))
        ids = [m['id'] for m in lista.data]
        self.assertIn(resp.data['id'], ids)

    def test_secretaria_nao_vinculada_nao_manda_pro_medico(self):
        self.client.force_authenticate(self.sec_solta)
        resp = self.client.post(
            reverse('mensagem-list'),
            {'destinatario': self.user_med_a.id, 'conteudo': 'oi'},
        )
        self.assertEqual(resp.status_code, 400)

    def test_medico_nao_manda_pra_outro_medico(self):
        self.client.force_authenticate(self.user_med_a)
        resp = self.client.post(
            reverse('mensagem-list'),
            {'destinatario': self.user_med_b.id, 'conteudo': 'colega'},
        )
        self.assertEqual(resp.status_code, 400)

    def test_remetente_e_sempre_o_request_user(self):
        # Cliente tenta forjar remetente=B; servidor ignora e usa o logado.
        self.client.force_authenticate(self.user_med_a)
        resp = self.client.post(
            reverse('mensagem-list'),
            {
                'destinatario': self.sec_a.id,
                'conteudo': 'forja',
                'remetente': self.user_med_b.id,
            },
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['remetente'], self.user_med_a.id)

    # --- isolamento de terceiros ----------------------------------------

    def test_terceiro_nao_ve_conversa_alheia(self):
        msg = Mensagem.objects.create(
            remetente=self.user_med_a,
            destinatario=self.sec_a,
            conteudo='particular',
        )
        # sec_solta não é participante: não vê na lista e recebe 404 no detalhe.
        self.client.force_authenticate(self.sec_solta)
        lista = self.client.get(reverse('mensagem-list'))
        self.assertEqual(list(lista.data), [])
        detalhe = self.client.get(reverse('mensagem-detail', args=[msg.id]))
        self.assertIn(detalhe.status_code, (403, 404))

    # --- conversa/<id>/ --------------------------------------------------

    def test_conversa_retorna_so_os_dois_em_ordem(self):
        m1 = Mensagem.objects.create(
            remetente=self.user_med_a, destinatario=self.sec_a, conteudo='1'
        )
        m2 = Mensagem.objects.create(
            remetente=self.sec_a, destinatario=self.user_med_a, conteudo='2'
        )
        # Ruído: conversa de A com outra secretária vinculada.
        sec_c = criar_secretaria('sec_c', self.medico_a)
        Mensagem.objects.create(
            remetente=self.user_med_a, destinatario=sec_c, conteudo='ruido'
        )

        self.client.force_authenticate(self.user_med_a)
        resp = self.client.get(
            reverse('mensagem-conversa', kwargs={'user_id': self.sec_a.id})
        )
        self.assertEqual(resp.status_code, 200)
        ids = [m['id'] for m in resp.data]
        self.assertEqual(ids, [m1.id, m2.id])

    def test_conversa_sem_vinculo_e_barrada(self):
        self.client.force_authenticate(self.sec_solta)
        resp = self.client.get(
            reverse('mensagem-conversa', kwargs={'user_id': self.user_med_a.id})
        )
        self.assertEqual(resp.status_code, 400)

    # --- marcar-lidas ----------------------------------------------------

    def test_marcar_lidas_afeta_so_recebidas_daquela_conversa(self):
        # Recebidas pelo médico A, vindas da sec_a -> devem virar lidas.
        recebida = Mensagem.objects.create(
            remetente=self.sec_a, destinatario=self.user_med_a, conteudo='r'
        )
        # Enviada por A -> NÃO deve mudar.
        enviada = Mensagem.objects.create(
            remetente=self.user_med_a, destinatario=self.sec_a, conteudo='e'
        )
        # Outra conversa (sec_c) -> NÃO deve mudar.
        sec_c = criar_secretaria('sec_c', self.medico_a)
        outra = Mensagem.objects.create(
            remetente=sec_c, destinatario=self.user_med_a, conteudo='o'
        )

        self.client.force_authenticate(self.user_med_a)
        resp = self.client.post(
            reverse('mensagem-marcar-lidas'), {'participante': self.sec_a.id}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['marcadas'], 1)

        recebida.refresh_from_db()
        enviada.refresh_from_db()
        outra.refresh_from_db()
        self.assertTrue(recebida.lida)
        self.assertFalse(enviada.lida)
        self.assertFalse(outra.lida)
