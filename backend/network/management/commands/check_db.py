# network/management/commands/check_db.py

from django.core.management.base import BaseCommand
from django.conf import settings
from network.models import Switches, Localizacao, AccessPoint

class Command(BaseCommand):
    help = 'Executa um diagnóstico completo do estado do banco de dados para verificar os dados do inventário.'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS("--- INICIANDO RAIO-X DO BANCO DE DADOS ---"))

        # 1. Verificar o caminho do banco de dados
        db_path = settings.DATABASES['default']['NAME']
        self.stdout.write(f"O terminal está usando o banco de dados em: {db_path}\n")

        # 2. Verificar Localizações
        try:
            total_locs = Localizacao.objects.count()
            loc_names = list(Localizacao.objects.values_list('nome', flat=True))
            self.stdout.write(self.style.SUCCESS(f"[OK] Encontradas {total_locs} localizações: {loc_names}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"[FALHA] Não foi possível buscar as localizações: {e}"))
            return

        # 3. Verificar contagem total de equipamentos
        total_sw = Switches.objects.count()
        total_ap = AccessPoint.objects.count()
        self.stdout.write(f"Contagem Total no Banco: {total_sw} Switches, {total_ap} Access Points.\n")

        # 4. Teste específico para o JB
        self.stdout.write(self.style.WARNING("--- Teste Específico para a Localização 'JB' ---"))
        try:
            jb = Localizacao.objects.get(nome='JB')
            jb_sw_count = Switches.objects.filter(localizacao=jb).count()
            self.stdout.write(f"Switches encontrados com a localização 'JB': {jb_sw_count}")

            # O teste crucial
            cafua_count = Switches.objects.filter(localizacao=jb, grupo='CAFUA').count()
            if cafua_count > 0:
                self.stdout.write(self.style.SUCCESS(f"[OK] Encontrados {cafua_count} switches no subgrupo 'CAFUA'."))
            else:
                self.stdout.write(self.style.ERROR("[FALHA] Nenhum switch encontrado para o subgrupo 'CAFUA'. O campo 'grupo' não foi salvo corretamente."))
        except Localizacao.DoesNotExist:
            self.stdout.write(self.style.ERROR("[FALHA] A localização 'JB' não existe no banco de dados."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"[FALHA] Um erro inesperado ocorreu: {e}"))
            
        self.stdout.write(self.style.SUCCESS("\n--- RAIO-X CONCLUÍDO ---"))