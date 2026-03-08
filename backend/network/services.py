import csv
from network.models import Grupo, Item  # ajuste para seus models reais

def importar_csv_e_criar_grupos(csv_obj, local):
    """
    Lê o CSV salvo no model CsvLocal e cria grupos no banco.
    """
    caminho = csv_obj.arquivo.path  # campo FileField do model

    with open(caminho, newline='', encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for linha in reader:
            nome_grupo = linha.get("grupo") or linha.get("nome_grupo")

            if not nome_grupo:
                continue

            Grupo.objects.get_or_create(
                nome=nome_grupo,
                local=local
            )