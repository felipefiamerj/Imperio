import csv
from django.core.management.base import BaseCommand
from network.models import Switches, Localizacao

class Command(BaseCommand):
    help = "Importa switches de um CSV e vincula à Localizacao (ION, PROJAC, JB)"

    def add_arguments(self, parser):
        parser.add_argument("csv_path", type=str)
        parser.add_argument("--localizacao", type=str, required=True)
        parser.add_argument("--grupo", type=str, required=False)

    def handle(self, *args, **options):
        csv_path = options["csv_path"]
        nome_localizacao = options["localizacao"].upper()
        grupo = options.get("grupo")

        localizacao, _ = Localizacao.objects.get_or_create(nome=nome_localizacao)

        criados = 0
        atualizados = 0

        with open(csv_path, newline="", encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)

            for row in reader:
                hostname = row.get("hostname") or row.get("name")
                ip = row.get("ip") or row.get("ip_address")
                modelo = row.get("modelo") or row.get("model")
                serial = row.get("serial_number") or row.get("serial")

                obj, created = Switches.objects.update_or_create(
                    hostname=hostname,
                    defaults={
                        "ip": ip,
                        "modelo": modelo,
                        "serial_number": serial,
                        "localizacao": localizacao,
                        "grupo": grupo,
                        "status": "ativo",
                    }
                )

                if created:
                    criados += 1
                else:
                    atualizados += 1

        self.stdout.write(self.style.SUCCESS(
            f"Import finalizado: {criados} criados, {atualizados} atualizados em {localizacao.nome}"
        ))