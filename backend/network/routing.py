# network/routing.py

from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    # Rota para Chat Privado/Global
    re_path(r'ws/chat/(?P<room_name>\w+)/$', consumers.ChatConsumer.as_asgi()),
    
    # Rota CORRIGIDA para o Copiloto de IA (ADICIONANDO A BARRA FINAL)
    re_path(r'ws/copiloto/$', consumers.CopilotoConsumer.as_asgi()),
]