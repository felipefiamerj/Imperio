# network/management/commands/limpar_dados.py

from django.core.management.base import BaseCommand
from django.db import transaction
from network.models import (
    Localizacao, Switches, AccessPoint, Seguranca, Portas, 
    Aci, Corporativo, Engenharia, Arista
)

# Esta é a nossa "Fonte da Verdade", baseada nos seus arquivos CSV.
# Ela diz quais modelos DEVERIAM existir em cada local.
MODELOS_VALIDOS_POR_LOCAL = {
    'ProjacEG': [Switches, AccessPoint, Seguranca],
    'ION': [Aci, Corporativo, Engenharia, Arista, Seguranca, Switches],
    'JB': [Switches], # <-- A REGRA MAIS IMPORTANTE: JB SÓ DEVE TER SWITCHES
}

# Lista de todos os modelos de inventário que gerenciamos
TODOS_OS_MODELOS = [
    Switches, AccessPoint, Seguranca, Portas, Aci, 
    Corporativo, Engenharia, Arista
]

class Command(BaseCommand):
    help = 'Limpa o banco de dados, removendo equipamentos de localizações onde eles não deveriam existir.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('--- Iniciando faxina no banco de dados ---'))

        for nome_local, modelos_validos in MODELOS_VALIDOS_POR_LOCAL.items():
            try:
                local_obj = Localizacao.objects.get(nome=nome_local)
                self.stdout.write(f"\nVerificando a localização: {nome_local}")

                # Itera em TODOS os modelos de equipamento
                for modelo_atual in TODOS_OS_MODELOS:
                    # Verifica se o modelo atual NÃO DEVERIA estar nesta localização
                    if modelo_atual not in modelos_validos:
                        
                        # Se encontrarmos registros onde não deveriam existir...
                        registros_para_apagar = modelo_atual.objects.filter(localizacao=local_obj)
                        
                        if registros_para_apagar.exists():
                            count = registros_para_apagar.count()
                            self.stdout.write(self.style.WARNING(
                                f"  -> Encontrados {count} registros de '{modelo_atual.__name__}' onde não deveriam existir. Apagando..."
                            ))
                            registros_para_apagar.delete()
                        else:
                            self.stdout.write(self.style.SUCCESS(
                                f"  -> Modelo '{modelo_atual.__name__}' está limpo (OK)."
                            ))

            except Localizacao.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Localização "{nome_local}" não encontrada. Pulando.'))

        self.stdout.write(self.style.SUCCESS('\n--- Faxina concluída com sucesso! ---'))