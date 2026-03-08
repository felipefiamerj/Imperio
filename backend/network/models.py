# network/models.py

from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


class Grupo(models.Model):
    nome = models.CharField(max_length=100)
    grupo_pai = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="subgrupos"
    )

    def __str__(self):
        return self.nome

# -------------------------
# Localização
# -------------------------
class Localizacao(models.Model):
    nome = models.CharField(max_length=100, unique=True, help_text="Ex: ProjacEG, ION, JB")
    descricao = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nome

# -------------------------
# Base Model for Consistency
# -------------------------
# -------------------------
# Base Model for Consistency
# -------------------------
class BaseEquipamento(models.Model):
    localizacao = models.ForeignKey(Localizacao, on_delete=models.SET_NULL, null=True, blank=True)
    hostname = models.CharField(max_length=200, blank=True, null=True)
    modelo = models.CharField(max_length=200, blank=True, null=True)
    serial_number = models.CharField(max_length=200, blank=True, null=True)
    ip = models.GenericIPAddressField(blank=True, null=True)
    sala_tecnica = models.CharField(max_length=200, blank=True, null=True)
    rack = models.CharField(max_length=200, blank=True, null=True)
    
    # 🔹 NOVO CAMPO: status do equipamento
    STATUS_EQUIPAMENTO = [
        ('ativo', 'Ativo'),
        ('em_manutencao', 'Em Manutenção'),
        ('descartado', 'Descartado'),
        ('estoque', 'Em Estoque'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_EQUIPAMENTO,
        default='ativo',
        db_index=True  # opcional: melhora performance em filtros
    )

    class Meta:
        abstract = True

    def __str__(self):
        return self.hostname or f"{self.__class__.__name__} ID {self.id}"

# -------------------------
# Equipment Models
# -------------------------
class AccessPoint(BaseEquipamento):
    sala = models.CharField(max_length=200, blank=True, null=True, help_text="Ex: Sala Técnica 1, ST-ION, etc.")
    interface = models.CharField(max_length=200, blank=True, null=True)

class Aci(BaseEquipamento):
    pass

class Arista(BaseEquipamento):
    pass

class Corporativo(BaseEquipamento):
    ios = models.CharField(max_length=200, blank=True, null=True)

class Engenharia(BaseEquipamento):
    ios = models.CharField(max_length=200, blank=True, null=True)

class Seguranca(BaseEquipamento):
    obs = models.TextField(blank=True, null=True)

class Switches(BaseEquipamento): 
    name = models.CharField(max_length=200, blank=True, null=True)
    device = models.CharField(max_length=200, blank=True, null=True)
    patrimonio = models.CharField(max_length=100, blank=True, null=True)
    andar = models.CharField(max_length=100, blank=True, null=True)
    local = models.CharField(max_length=200, blank=True, null=True)
    quantidade_portas = models.CharField(max_length=50, blank=True, null=True)
    ios = models.CharField(max_length=200, blank=True, null=True)
    tipo = models.CharField(max_length=100, blank=True, null=True)
    obs = models.TextField(blank=True, null=True)
    grupo = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    
    def __str__(self):
        return self.hostname or self.name or f"Switch ID {self.id}"

# --- Portas Model (Corrected) ---
class Portas(models.Model):
    localizacao = models.ForeignKey(Localizacao, on_delete=models.SET_NULL, null=True, blank=True)
    switch = models.ForeignKey(Switches, on_delete=models.CASCADE, related_name='portas_switch', null=True, blank=True)
    nome = models.CharField(max_length=100)
    utilizacao = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        return f"{self.switch.hostname if self.switch else 'N/A'} - {self.nome}"

# -------------------------
# Other Models (Restored & Corrected)
# -------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    aprovado = models.BooleanField(default=False)
    cargo = models.CharField(max_length=100, blank=True, null=True)
    email_corporativo = models.EmailField(max_length=254, blank=True, null=True)  # novo campo
    cpf = models.CharField(max_length=14, blank=True, null=True)                  # novo campo
    telefone = models.CharField(max_length=15, blank=True, null=True)             # novo campo
    foto = models.ImageField(upload_to='perfil_fotos/', blank=True, null=True)    # novo campo

    def __str__(self):
        return f"Perfil de {self.user.username}"

class Chamado(models.Model):
    STATUS_CHOICES = [
        ('aberto', 'Aberto'),
        ('em_atendimento', 'Em Atendimento'),
        ('pendente', 'Pendente'),
        ('resolvido', 'Resolvido'),
        ('fechado', 'Fechado'),
        ('cancelado', 'Cancelado')
    ]

    PRIORIDADE_CHOICES = [
        ('P1', 'Urgente'),
        ('P2', 'Alta'),
        ('P3', 'Média'),
        ('P4', 'Baixa')
    ]

    CATEGORIA_CHOICES = [
        ('instalacao', 'Instalação'),
        ('gestao_cabos', 'Rede Cabeada'),
        ('gestao_wireless', 'Rede Wireless'),
        ('manutencao', 'Manutenção'),
        ('falha', 'Falha'),
        ('outro', 'Outro')
    ]

    titulo = models.CharField(max_length=200)
    id_chamado_externo = models.CharField(max_length=50, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='aberto')
    prioridade = models.CharField(max_length=2, choices=PRIORIDADE_CHOICES, default='P4')
    categoria = models.CharField(max_length=20, choices=CATEGORIA_CHOICES, default='outro')
    descricao = models.TextField()
    solucao_aplicada = models.TextField(blank=True, null=True)

    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='chamados_criados',
        on_delete=models.PROTECT
    )

    atribuido_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='chamados_atribuidos',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    data_abertura = models.DateTimeField(auto_now_add=True)
    data_fechamento = models.DateTimeField(null=True, blank=True)

    # Equipamento associado (defeituoso)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chamados_como_associado'
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    equipamento_associado = GenericForeignKey('content_type', 'object_id')

    # Equipamento antigo
    content_type_antigo = models.ForeignKey(
        ContentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chamados_como_antigo'
    )
    object_id_antigo = models.PositiveIntegerField(null=True, blank=True)
    equipamento_antigo = GenericForeignKey('content_type_antigo', 'object_id_antigo')

    # Equipamento novo
    content_type_novo = models.ForeignKey(
        ContentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chamados_como_novo'
    )
    object_id_novo = models.PositiveIntegerField(null=True, blank=True)
    equipamento_novo = GenericForeignKey('content_type_novo', 'object_id_novo')

    inventario_atualizado = models.BooleanField(
        default=False,
        help_text="Indica se o inventário já foi ajustado com base neste chamado"
    )

# Equipamento ANTIGO (a ser substituído ou removido)
equipamento_antigo = GenericForeignKey('content_type_antigo', 'object_id_antigo')
content_type_antigo = models.ForeignKey(
    ContentType, 
    on_delete=models.SET_NULL, 
    null=True, 
    blank=True,
    related_name='chamados_como_antigo'
)
object_id_antigo = models.PositiveIntegerField(null=True, blank=True)

# Equipamento NOVO (instalado como substituto)
equipamento_novo = GenericForeignKey('content_type_novo', 'object_id_novo')
content_type_novo = models.ForeignKey(
    ContentType, 
    on_delete=models.SET_NULL, 
    null=True, 
    blank=True,
    related_name='chamados_como_novo'
)
object_id_novo = models.PositiveIntegerField(null=True, blank=True)

# Controle de sincronização
inventario_atualizado = models.BooleanField(
    default=False, 
    help_text="Indica se o inventário já foi ajustado com base neste chamado"
)

class AtualizacaoChamado(models.Model):
    chamado = models.ForeignKey(Chamado, related_name='atualizacoes', on_delete=models.CASCADE)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    anotacao = models.TextField()
    data_criacao = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"Atualização em {self.chamado.titulo}"
    class Meta: ordering = ['data_criacao']

class SalaDeChat(models.Model):
    nome = models.CharField(max_length=255, unique=True)
    def __str__(self): return self.nome

class MensagemDeChat(models.Model):
    sala = models.ForeignKey(SalaDeChat, on_delete=models.CASCADE, related_name='mensagens')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mensagens_enviadas')
    texto = models.TextField()
    data_criacao = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['data_criacao']
    def __str__(self): return f'Mensagem de {self.autor.username}'

class ServicoCaboUTP(models.Model):
    descricao = models.TextField()
    data = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"Serviço UTP - {self.id}"

# Em network/models.py, dentro da classe Chamado:

# Equipamentos envolvidos na ação
equipamento_antigo = GenericForeignKey('content_type_antigo', 'object_id_antigo')
content_type_antigo = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True, related_name='chamados_como_antigo')
object_id_antigo = models.PositiveIntegerField(null=True, blank=True)

equipamento_novo = GenericForeignKey('content_type_novo', 'object_id_novo')
content_type_novo = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True, related_name='chamados_como_novo')
object_id_novo = models.PositiveIntegerField(null=True, blank=True)

# Status de sincronização
inventario_atualizado = models.BooleanField(default=False, help_text="Indica se o inventário já foi ajustado com base neste chamado")

# Em BaseEquipamento ou nos modelos específicos

# -------------------------
# Movimentação de Estoque
# -------------------------
class MovimentacaoEstoque(models.Model):
    TIPO_MOVIMENTACAO = [
        ('entrada', 'Entrada no Estoque'),
        ('saida', 'Saída do Estoque'),
        ('ajuste', 'Ajuste de Inventário'),
    ]
    
    tipo = models.CharField(max_length=10, choices=TIPO_MOVIMENTACAO)
    equipamento_tipo = models.CharField(max_length=50)  # 'accesspoint', 'switches', etc.
    equipamento_id = models.PositiveIntegerField()
    modelo = models.CharField(max_length=200, blank=True)
    serial_number = models.CharField(max_length=200, blank=True)
    hostname = models.CharField(max_length=200, blank=True)
    status_anterior = models.CharField(max_length=20, blank=True)
    status_novo = models.CharField(max_length=20)
    localizacao = models.ForeignKey(Localizacao, on_delete=models.SET_NULL, null=True, blank=True)
    chamado_relacionado = models.ForeignKey(Chamado, on_delete=models.SET_NULL, null=True, blank=True)
    tecnico = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    observacoes = models.TextField(blank=True)
    data_criacao = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.equipamento_tipo} ID {self.equipamento_id}"
    
    class Meta:
        ordering = ['-data_criacao']
        verbose_name = "Movimentação de Estoque"
        verbose_name_plural = "Movimentações de Estoque"

# -------------------------
# CSV por Localização esse é o passo 1 ?
# -------------------------
class CsvLocal(models.Model):
    localizacao = models.ForeignKey(Localizacao, on_delete=models.CASCADE, related_name="csvs")
    arquivo = models.FileField(upload_to="csvs/")
    nome_exibicao = models.CharField(max_length=150, blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.localizacao.nome} - {self.nome_exibicao or self.arquivo.name}"