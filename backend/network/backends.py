# network/backends.py

from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

class ApprovalBackend(ModelBackend):
    """
    Autentica o usuário e verifica se a conta foi aprovada manualmente.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        
        # 1. Tenta encontrar o usuário pelo username ou email
        try:
            user = UserModel.objects.get(Q(username=username) | Q(email=username))
        except UserModel.DoesNotExist:
            return None # Usuário não encontrado
        
        # 2. Verifica a senha
        if user.check_password(password):
            # 3. VERIFICAÇÃO DE APROVAÇÃO CRÍTICA
            # Se a conta não foi aprovada manualmente, retorna None (Login falha)
            if not user.userprofile.aprovado:
                return None 
            
            return user # Usuário aprovado e senha correta
        return None