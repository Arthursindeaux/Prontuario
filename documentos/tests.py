from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User, Medico, SecretariaMedico
from pacientes.models import Paciente
from .models import Documento


def criar_medico(username, pin):
    user = User.objects.create_user(
        username, password='x', papel=User.Papel.MEDICO, nome_completo=username
    )
    return user, Medico.objects.create(user=user, pin=pin)


class DocumentoIsolamentoTests(APITestCase):
    """Isolamento do dado CLÍNICO. Diferença-chave vs agenda: nem a secretária
    VINCULADA alcança — o acesso administrativo NÃO abre a porta do clínico."""

    def setUp(self):
        self.user_a, self.medico_a = criar_medico('dr_a', '111111')
        self.user_b, self.medico_b = criar_medico('dr_b', '222222')

        self.pac_a = Paciente.objects.create(
            medico=self.medico_a, nome_completo='Paciente do A'
        )
        self.pac_b = Paciente.objects.create(
            medico=self.medico_b, nome_completo='Paciente do B'
        )
        self.doc_a = Documento.objects.create(
            medico=self.medico_a,
            paciente=self.pac_a,
            tipo=Documento.Tipo.RECEITA,
            conteudo='Receita do A',
        )
        self.doc_b = Documento.objects.create(
            medico=self.medico_b,
            paciente=self.pac_b,
            tipo=Documento.Tipo.ATESTADO,
            conteudo='Atestado do B',
        )

        # Secretária VINCULADA ao médico A — ainda assim não pode ver clínico.
        self.sec = User.objects.create_user(
            'sec', password='x', papel=User.Papel.SECRETARIA
        )
        SecretariaMedico.objects.create(secretaria=self.sec, medico=self.medico_a)

    # --- médico x médico ---

    def test_medico_dono_ve_seus_documentos(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.get(reverse('documento-list'))
        ids = [d['id'] for d in resp.data]
        self.assertIn(self.doc_a.id, ids)
        self.assertNotIn(self.doc_b.id, ids)

    def test_medico_nao_ve_documento_de_outro(self):
        self.client.force_authenticate(self.user_a)
        detalhe = self.client.get(
            reverse('documento-detail', args=[self.doc_b.id])
        )
        self.assertEqual(detalhe.status_code, 404)

    def test_medico_cria_documento_como_dono_automatico(self):
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('documento-list'),
            {
                'paciente': self.pac_a.id,
                'tipo': Documento.Tipo.RELATORIO,
                'conteudo': 'Relatório clínico',
            },
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['medico'], self.medico_a.id)
        self.assertFalse(resp.data['assinado'])

    def test_medico_nao_anexa_documento_a_paciente_alheio(self):
        # Mesmo mandando medico não importa: o paciente é de B -> rejeitado.
        self.client.force_authenticate(self.user_a)
        resp = self.client.post(
            reverse('documento-list'),
            {
                'paciente': self.pac_b.id,
                'tipo': Documento.Tipo.RECEITA,
                'conteudo': 'invasao',
            },
        )
        self.assertEqual(resp.status_code, 400)

    # --- secretária SEMPRE barrada no clínico (mesmo vinculada) ---

    def test_secretaria_vinculada_barrada_na_lista(self):
        self.client.force_authenticate(self.sec)
        self.assertEqual(
            self.client.get(reverse('documento-list')).status_code, 403
        )

    def test_secretaria_vinculada_barrada_no_detalhe_do_seu_medico(self):
        # Nem o documento do médico A (a quem ela é vinculada) ela alcança.
        self.client.force_authenticate(self.sec)
        self.assertEqual(
            self.client.get(
                reverse('documento-detail', args=[self.doc_a.id])
            ).status_code,
            403,
        )

    def test_secretaria_nao_cria_documento(self):
        self.client.force_authenticate(self.sec)
        resp = self.client.post(
            reverse('documento-list'),
            {
                'paciente': self.pac_a.id,
                'tipo': Documento.Tipo.RECEITA,
                'conteudo': 'nao deveria',
            },
        )
        self.assertEqual(resp.status_code, 403)
