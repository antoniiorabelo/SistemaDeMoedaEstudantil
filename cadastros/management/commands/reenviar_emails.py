from django.core.management.base import BaseCommand

from cadastros.notificacoes import reenviar_pendentes


class Command(BaseCommand):
    help = 'Reenvia notificações pendentes ou que falharam.'

    def handle(self, *args, **options):
        quantidade = reenviar_pendentes()
        self.stdout.write(self.style.SUCCESS(f'{quantidade} notificação(ões) processada(s).'))
