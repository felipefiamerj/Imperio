# network/consumers.py

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.db.models import Count
from .models import MensagemDeChat, SalaDeChat, Chamado, Localizacao
from .models import (
    AccessPoint, Aci, Arista, Corporativo, Engenharia,
    Portas, Switches, Seguranca # Importe os 8 modelos
)

# Mapeamento interno para os modelos de inventário
INVENTORY_MODEL_MAP = {
    'switch': Switches, 'switches': Switches,
    'accesspoint': AccessPoint, 'accesspoints': AccessPoint,
    'aci': Aci, 'arista': Arista,
    'corporativo': Corporativo, 'engenharia': Engenharia,
    'porta': Portas, 'portas': Portas, 'seguranca': Seguranca,
}

# --- CONSUMER PARA CHAT CORPORATIVO (Privado e Global) ---
class ChatConsumer(AsyncWebsocketConsumer):
    # ... (O código do ChatConsumer que você me enviou anteriormente está correto e deve ser mantido) ...
    # ... (Mantenha todos os seus métodos aqui) ...
    pass


# --- CONSUMER PARA COPILOTO DE IA (LÓGICA FINAL) ---
class CopilotoConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()

    async def disconnect(self, close_code):
        pass

    # --- FUNÇÕES DE CONSULTA AO BANCO DE DADOS (SÍNCRONAS) ---
    
    @sync_to_async
    def get_chamado_status(self, query):
        search_term = query.strip()
        try:
            if search_term.upper().startswith('SCTASK'):
                chamado = Chamado.objects.get(id_chamado_externo__iexact=search_term)
            else:
                chamado = Chamado.objects.filter(titulo__icontains=search_term).order_by('-data_abertura').first()
                if not chamado:
                     return f"Não encontrei chamados com o termo '{search_term}'."

        except Chamado.DoesNotExist:
            return f"Desculpe, o chamado com ID {search_term} não foi encontrado no sistema."
        
        return (
            f"Status do Chamado: **{chamado.get_status_display()}**.\n"
            f"Prioridade: {chamado.get_prioridade_display()}.\n"
            f"Atribuído a: {chamado.atribuido_a.username if chamado.atribuido_a else 'Não Atribuído'}."
        )

    @sync_to_async
    def get_network_health(self):
        total_chamados = Chamado.objects.count()
        chamados_abertos = Chamado.objects.filter(status='aberto').count()
        chamados_p1 = Chamado.objects.filter(prioridade='P1').count()
        
        return (
            f"Status Geral: {total_chamados} chamados no total.\n"
            f"- Chamados Ativos (Aberto/Pendente): {chamados_abertos}.\n"
            f"- Prioridade Crítica (P1): {chamados_p1}.\n"
            "A rede está estável, mas requer atenção nos chamados em aberto."
        )

    @sync_to_async
    def get_inventory_status(self, question):
        """ Tenta encontrar uma Localizacao e um Tipo de Equipamento na pergunta. """
        
        question_lower = question.lower()
        location_name = None
        
        # 1. Tenta identificar a Localização
        for loc in Localizacao.objects.all():
            if loc.nome.lower() in question_lower:
                location_name = loc.nome
                break
        
        if not location_name:
            return "Por favor, especifique uma localização (ProjacEG, ION ou JB) para a consulta de inventário."

        # 2. Tenta identificar o Tipo de Equipamento
        model_key = None
        for key in INVENTORY_MODEL_MAP.keys():
            if key in question_lower:
                model_key = key
                break
        
        if not model_key:
            return f"Especifique o tipo de equipamento que deseja verificar em {location_name} (ex: Switches, AccessPoint)."

        # 3. Executa a Consulta
        model = INVENTORY_MODEL_MAP[model_key]
        localizacao_obj = Localizacao.objects.get(nome=location_name)
        
        total_count = model.objects.filter(localizacao=localizacao_obj).count()
        online_count = model.objects.filter(localizacao=localizacao_obj, status__iexact='up').count()
        
        return (
            f"Inventário em **{location_name}**: Encontrei {total_count} ativos '{model.__name__}'.\n"
            f"Status: **{online_count} online** / {total_count - online_count} inativos."
        )

    # --- RECEBIMENTO DA MENSAGEM (ASSÍNCRONA) ---
    async def receive(self, text_data):
        data = json.loads(text_data)
        question = data.get('question', '').strip()
        response_text = "Não entendi sua pergunta. Por favor, pergunte sobre um chamado, a saúde da rede ou o inventário por localização."

        try:
            # 1. Busca por status de Chamado (SCTASK)
            if 'chamado' in question.lower() or question.upper().startswith('SCTASK'):
                response_text = await self.get_chamado_status(question)
                
            # 2. Busca por saúde geral
            elif 'saúde' in question.lower() or 'status' in question.lower() or 'geral' in question.lower():
                 response_text = await self.get_network_health()
            
            # 3. Busca por INVENTÁRIO (Usando as novas localizações)
            elif 'inventário' in question.lower() or 'equipamento' in question.lower() or 'switches' in question.lower():
                 response_text = await self.get_inventory_status(question)
            
            # Envia a resposta de volta para o cliente
            await self.send(text_data=json.dumps({
                'response': response_text
            }))

        except Exception as e:
            print(f"Erro no CopilotoConsumer: {e}")
            await self.send(text_data=json.dumps({
                'response': f'Erro interno do servidor: Não foi possível processar a consulta. ({e})'
            }))