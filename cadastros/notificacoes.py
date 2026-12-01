import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import NotificacaoEmail

logger = logging.getLogger(__name__)


def enviar_notificacao(notificacao_id):
    aviso = NotificacaoEmail.objects.get(pk=notificacao_id)
    if aviso.status == NotificacaoEmail.Status.ENVIADA:
        return
    try:
        enviados = send_mail(aviso.assunto, aviso.corpo, settings.DEFAULT_FROM_EMAIL, [aviso.destinatario], fail_silently=False)
        if enviados != 1:
            raise RuntimeError('O backend de e-mail não confirmou o envio.')
    except Exception as error:
        logger.exception('Falha no envio da notificação %s', aviso.pk)
        NotificacaoEmail.objects.filter(pk=aviso.pk).update(
            status=NotificacaoEmail.Status.ERRO, tentativas=F('tentativas') + 1, ultimo_erro=str(error)[:1000])
    else:
        NotificacaoEmail.objects.filter(pk=aviso.pk).update(
            status=NotificacaoEmail.Status.ENVIADA, tentativas=F('tentativas') + 1,
            ultimo_erro='', enviado_em=timezone.now())


def reenviar_pendentes():
    ids = list(NotificacaoEmail.objects.exclude(status=NotificacaoEmail.Status.ENVIADA).values_list('pk', flat=True))
    for notificacao_id in ids:
        enviar_notificacao(notificacao_id)
    return len(ids)


def _agendar(destinatario, assunto, corpo, **origem):
    aviso = NotificacaoEmail.objects.create(destinatario=destinatario, assunto=assunto, corpo=corpo, **origem)
    transaction.on_commit(lambda: enviar_notificacao(aviso.pk), robust=True)


def notificar_distribuicao(distribuicao):
    _agendar(
        distribuicao.aluno.usuario.email, 'Você recebeu moedas estudantis',
        f'{distribuicao.professor.usuario.nome} enviou {distribuicao.quantidade} moedas para você. '
        f'Motivo: {distribuicao.motivo}',
        distribuicao=distribuicao)


def notificar_resgate(resgate):
    vantagem = resgate.vantagem
    mensagem = f'Cupom {resgate.codigo_cupom} para {vantagem.descricao}. Custo: {resgate.custo_registrado} moedas.'
    for destinatario in (resgate.aluno.usuario.email, vantagem.empresa.usuario.email):
        _agendar(destinatario, 'Cupom de vantagem estudantil', mensagem, resgate=resgate)
