import os
import pandas as pd
import unicodedata
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import transaction

from network.models import (
    AccessPoint, Aci, Arista, Corporativo, Engenharia,
    Portas, Switches, Seguranca, Localizacao
)

# ---------------- CONFIG ---------------- #

MODEL_MAP = {
    'switches': Switches,
    'accesspoint': AccessPoint,
    'aci': Aci,
    'arista': Arista,
    'corporativo': Corporativo,
    'engenharia': Engenharia,
    'porta': Portas,
    'seguranca': Seguranca,
}

FILE_METADATA_MAP = {
    'CAFUA': {'location_name': 'JB', 'model_key': 'switches'},
    'CED': {'location_name': 'JB', 'model_key': 'switches'},
    'CGE IC 340': {'location_name': 'JB', 'model_key': 'switches'},
    'CGJ': {'location_name': 'JB', 'model_key': 'switches'},
    'CIRION': {'location_name': 'JB', 'model_key': 'switches'},
    'CPA': {'location_name': 'JB', 'model_key': 'switches'},
    'CPP': {'location_name': 'JB', 'model_key': 'switches'},
    'CT ARTE': {'location_name': 'JB', 'model_key': 'switches'},
    'CT2': {'location_name': 'JB', 'model_key': 'switches'},
    'CTCV': {'location_name': 'JB', 'model_key': 'switches'},
    'CTRS': {'location_name': 'JB', 'model_key': 'switches'},
    'CTWEB': {'location_name': 'JB', 'model_key': 'switches'},
    'DC COBERTURA': {'location_name': 'JB', 'model_key': 'switches'},
    'DC1': {'location_name': 'JB', 'model_key': 'switches'},
    'DC2': {'location_name': 'JB', 'model_key': 'switches'},
    'DECOM': {'location_name': 'JB', 'model_key': 'switches'},
    'FAN': {'location_name': 'JB', 'model_key': 'switches'},
    'GRUPO CENTRAL TECNICA': {'location_name': 'JB', 'model_key': 'switches'},
    'IC MAQUINA': {'location_name': 'JB', 'model_key': 'switches'},
    'ILHA D13': {'location_name': 'JB', 'model_key': 'switches'},
    'INEWS': {'location_name': 'JB', 'model_key': 'switches'},
    'INFOGLOBO': {'location_name': 'JB', 'model_key': 'switches'},
    'JB695': {'location_name': 'JB', 'model_key': 'switches'},
    'LQ303 CGE': {'location_name': 'JB', 'model_key': 'switches'},
    'LQ303': {'location_name': 'JB', 'model_key': 'switches'},
    'PL70': {'location_name': 'JB', 'model_key': 'switches'},
    'PL244': {'location_name': 'JB', 'model_key': 'switches'},
    'PL256': {'location_name': 'JB', 'model_key': 'switches'},
    'PRJ': {'location_name': 'JB', 'model_key': 'switches'},
    'SALA FIBRA': {'location_name': 'JB', 'model_key': 'switches'},
    'SALA FRIA': {'location_name': 'JB', 'model_key': 'switches'},
    'SALA MICROONDAS': {'location_name': 'JB', 'model_key': 'switches'},
    'SALA PRESTADORES': {'location_name': 'JB', 'model_key': 'switches'},
    'SUMARE': {'location_name': 'JB', 'model_key': 'switches'},
    'UP LINK': {'location_name': 'JB', 'model_key': 'switches'},

    'ACCESS POINT': {'location_name': 'PROJAC', 'model_key': 'accesspoint'},
    'MG2': {'location_name': 'PROJAC', 'model_key': 'switches'},
    'SEGURANCA': {'location_name': 'PROJAC', 'model_key': 'seguranca'},
    'SWITCH': {'location_name': 'PROJAC', 'model_key': 'switches'},

    'ACI': {'location_name': 'ION', 'model_key': 'aci'},
    'ARISTA': {'location_name': 'ION', 'model_key': 'arista'},
    'CORPORATIVO': {'location_name': 'ION', 'model_key': 'corporativo'},
    'ENGENHARIA': {'location_name': 'ION', 'model_key': 'engenharia'},
    'WAN FW': {'location_name': 'ION', 'model_key': 'seguranca'},
}

COLUMN_MAPPING = {
    'HOST_NAME': 'hostname',
    'AP NAME': 'hostname',
    'MODELO': 'modelo',
    'AP MODEL': 'modelo',
    'IP': 'ip',
    'IP ADDRESS': 'ip',
    'SERIAL': 'serial_number',
    'SERVICE TAG (SERIAL)': 'serial_number',
    'RACK': 'rack',
    'SALA': 'sala_tecnica',
    'PATRIMONIO': 'patrimonio',
    'ANDAR': 'andar',
    'LOCAL': 'local',
    'TIPO': 'tipo',
    'OBS': 'obs',
}

def normalize(text):
    text = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('ASCII')
    return text.upper().replace('_', ' ').strip()

class Command(BaseCommand):
    help = "Importador definitivo de CSV para o inventário"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS("\n🚀 Iniciando importação dos CSVs...\n"))

        base_dir = os.path.join(settings.BASE_DIR, "csv_data")
        files = [f for f in os.listdir(base_dir) if f.endswith(".csv")]

        for model in set(MODEL_MAP.values()):
            model.objects.all().delete()

        total = 0

        for file_name in files:
            base_name = normalize(file_name.replace(".csv", ""))
            metadata = FILE_METADATA_MAP.get(base_name)

            if not metadata:
                self.stdout.write(self.style.WARNING(f"⚠️ Arquivo ignorado: {file_name}"))
                continue

            localizacao, _ = Localizacao.objects.get_or_create(nome=metadata["location_name"])
            model_class = MODEL_MAP[metadata["model_key"]]

            df = pd.read_csv(os.path.join(base_dir, file_name), dtype=str).fillna("")
            df.rename(columns=COLUMN_MAPPING, inplace=True)

            valid_fields = {f.name for f in model_class._meta.fields}
            objs = []

            for _, row in df.iterrows():
                data = {k: v for k, v in row.to_dict().items() if k in valid_fields}
                obj = model_class(localizacao=localizacao, **data)

                if hasattr(obj, "grupo"):
                    obj.grupo = base_name

                objs.append(obj)

            model_class.objects.bulk_create(objs)
            total += len(objs)

            self.stdout.write(self.style.SUCCESS(f"✅ {file_name} → {metadata['location_name']} ({len(objs)} registros)"))

        self.stdout.write(self.style.SUCCESS(f"\n🎯 Importação finalizada com sucesso! Total: {total} registros\n"))