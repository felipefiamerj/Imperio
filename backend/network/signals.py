from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Chamado

@receiver(post_save, sender=Chamado)
def atualizar_inventario_apos_chamado(sender, instance, **kwargs):
    """
    Atualiza o inventário automaticamente quando um chamado é resolvido/fechado
    e envolve troca de equipamentos.
    """
    # Só processa se for um status final e ainda não foi sincronizado
    if instance.status in ['resolvido', 'fechado'] and not instance.inventario_atualizado:
        try:
            # 1. Se houver equipamento ANTIGO, marque como descartado ou remova
            if instance.equipamento_antigo:
                # Ex: adicionar campo 'status' nos modelos de equipamento no futuro
                # Por enquanto, podemos apenas registrar no log ou em uma tabela de histórico
                pass

            # 2. Se houver equipamento NOVO, garanta que está na localização correta
            if instance.equipamento_novo and instance.equipamento_associado:
                # Ex: sincronizar localização do novo equipamento com o do associado
                equip_novo = instance.equipamento_novo
                equip_associado = instance.equipamento_associado
                if hasattr(equip_novo, 'localizacao') and hasattr(equip_associado, 'localizacao'):
                    equip_novo.localizacao = equip_associado.localizacao
                    equip_novo.save()

            # 3. Marca como atualizado
            instance.inventario_atualizado = True
            Chamado.objects.filter(pk=instance.pk).update(inventario_atualizado=True)

        except Exception as e:
            # Em produção, use logging
            print(f"Erro ao atualizar inventário do chamado {instance.id}: {e}")