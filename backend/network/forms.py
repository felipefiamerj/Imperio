# network/forms.py

from django import forms
from .models import CsvLocal
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from .models import UserProfile, Chamado, AtualizacaoChamado, Localizacao
from django.contrib.contenttypes.models import ContentType
from .models import AccessPoint, Switches 

class CsvLocalForm(forms.ModelForm):
    class Meta:
        model = CsvLocal
        fields = ["localizacao", "arquivo", "nome_exibicao"]

# --- Formulário de Registo de Usuário ---
class UserRegistrationForm(UserCreationForm):
    # CAMPOS DE SENHA DO USERCREATIONFORM (necessários para a validação)
    # NOTA: O UserCreationForm já cria os campos 'password' e 'password2' com validação.
    # A redefinição deles aqui é geralmente para customização do widget ou label.
    # O Django internamente se refere a eles como 'password' e 'password2'.
    
    # Campos customizados que serão associados ao UserProfile
    email_corporativo = forms.EmailField(
        label="E-mail Corporativo",
        max_length=254,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'seu.nome@stefanini.com'})
    )
    cpf = forms.CharField(
        label="CPF",
        max_length=14,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '000.000.000-00'})
    )
    telefone = forms.CharField( 
        label="Celular",
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(00) 00000-0000'})
    )
    foto = forms.ImageField(
        label="Foto de Perfil",
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email_corporativo', 'cpf', 'telefone', 'foto',)

    # O UserCreationForm já cuida da validação de senhas. Se você reescrever
    # clean_password2, deve garantir que a lógica seja compatível.
    # A implementação padrão já faz a checagem, então este método é opcional
    # a menos que haja uma regra de validação extra.
    
    def clean_email_corporativo(self):
        email = self.cleaned_data.get('email_corporativo')
        
        # Sua lógica de validação de domínio corporativo deve ir aqui
        
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Este e-mail corporativo já está em uso.")
            
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email_corporativo']
        
        if commit:
            user.save()
            # CRIAÇÃO ROBUSTA DO USERPROFILE: 
            UserProfile.objects.create(
                user=user,
                email_corporativo=self.cleaned_data['email_corporativo'],
                cpf=self.cleaned_data.get('cpf'),
                telefone=self.cleaned_data.get('telefone'), 
                foto=self.cleaned_data.get('foto'),
                aprovado=False 
            )
        return user

# --- Formulários do Módulo de Chamados ---
class ChamadoForm(forms.ModelForm):
    atribuido_a = forms.ModelChoiceField(
        queryset=User.objects.filter(is_staff=True),
        required=False,
        label="Atribuir a (Opcional)"
    )

    class Meta:
        model = Chamado
        fields = ['titulo', 'id_chamado_externo', 'categoria', 'prioridade', 'descricao', 'atribuido_a']
        widgets = {
            'titulo': forms.TextInput(attrs={'class': 'form-control'}),
            'id_chamado_externo': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'prioridade': forms.Select(attrs={'class': 'form-select'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'atribuido_a': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'id_chamado_externo': 'ID do Chamado Externo (Opcional)',
        }

class AtualizacaoChamadoForm(forms.ModelForm):
    class Meta:
        model = AtualizacaoChamado
        fields = ['anotacao']
        widgets = {
            'anotacao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Adicione uma nova anotação de trabalho aqui...'
            }),
        }
        labels = {'anotacao': ''}

class ChamadoUpdateForm(forms.ModelForm):
    # ... campos existentes ...

    # Campos para equipamentos (opcional: pode ser preenchido na view ou via interface)
    equipamento_antigo_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    equipamento_novo_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    tipo_equipamento = forms.ChoiceField(
        choices=[
            ('accesspoint', 'Access Point'),
            ('switches', 'Switch'),
            ('aci', 'ACI'),
            # adicione outros
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Chamado
        fields = ['status', 'prioridade', 'atribuido_a', 'equipamento_antigo_id', 'equipamento_novo_id', 'tipo_equipamento']

# --- FORMULÁRIO AJUSTADO PARA IMPORTAÇÃO DE INVENTÁRIO ---
# network/forms.py

# --- FUNÇÃO PARA FORMULÁRIOS DINÂMICOS DE EQUIPAMENTOS ---
from .models import (
    AccessPoint, Aci, Arista, Corporativo, Engenharia,
    Seguranca, Switches, Portas
)

def get_equipment_form(model_class):
    """
    Retorna um ModelForm dinâmico para qualquer modelo de equipamento.
    """
    class DynamicEquipmentForm(forms.ModelForm):
        class Meta:
            model = model_class  # ✅ Agora é claro que vem do parâmetro
            fields = '__all__'
            widgets = {
                'descricao': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
                'obs': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
                'localizacao': forms.Select(attrs={'class': 'form-select'}),
            }

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Opcional: personalizar labels ou campos aqui
            if 'localizacao' in self.fields:
                self.fields['localizacao'].empty_label = "Selecione uma localização"

    return DynamicEquipmentForm