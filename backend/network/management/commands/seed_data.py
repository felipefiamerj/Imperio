# network/management/commands/seed_data.py

from django.core.management.base import BaseCommand
from network.models import Localizacao

class Command(BaseCommand):
    help = 'Cria os dados iniciais essenciais para o sistema, como as Localizações.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Iniciando o seeding do banco de dados...')
        
        localizacoes_para_criar = ['JB', 'ION', 'ProjacEG']
        criados_count = 0
        
        for nome_local in localizacoes_para_criar:
            # O método get_or_create evita criar duplicatas se o comando for rodado mais de uma vez
            local_obj, created = Localizacao.objects.get_or_create(nome=nome_local)
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'Localização "{nome_local}" criada com sucesso.'))
                criados_count += 1
            else:
                self.stdout.write(self.style.NOTICE(f'Localização "{nome_local}" já existe.'))
                
        self.stdout.write(self.style.SUCCESS(f'\nSeeding concluído! {criados_count} novas localizações criadas.'))