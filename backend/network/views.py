# network/views.py

import json
import pandas as pd
from .forms import CsvLocalForm
from network.models import Localizacao, CsvLocal, Switches
from django.shortcuts import render, get_object_or_404, redirect
from django.http import Http404, JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, F, Q
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.urls import reverse
from django.contrib.auth.decorators import user_passes_test
from .forms import get_equipment_form  # Vamos criar este helper
from .models import MovimentacaoEstoque
import csv
from datetime import datetime, timedelta
from django.http import HttpResponse
from django.http import JsonResponse
from itertools import chain
from django.db.models import Count, Q



# Importe os formulários necessários
from .forms import UserRegistrationForm, ChamadoForm, AtualizacaoChamadoForm, ChamadoUpdateForm

# Importe todos os modelos necessários
from .models import (
    AccessPoint, Aci, Arista, Corporativo, Engenharia,
    Portas, Switches, Seguranca, UserProfile, Chamado, AtualizacaoChamado,
    MensagemDeChat, SalaDeChat, Localizacao
)

def normalizar_coluna(nome):
    return nome.strip().lower().replace(" ", "").replace("_", "")

# helpers - colocar no topo de views.py
def normalize_equipment_list(equipment_list):
    normalized = []

    def first_nonempty(obj, *attrs):
        for a in attrs:
            if hasattr(obj, a):
                val = getattr(obj, a)
                if val not in (None, ""):
                    return val
        return None

    for item in equipment_list:
        normalized.append({
            "id": getattr(item, "id", None),
            "hostname": first_nonempty(item, "hostname", "name"),
            "modelo": first_nonempty(item, "modelo", "model", "device_model"),
            "ip": first_nonempty(item, "ip", "ip_address"),
            "service_tag": getattr(item, "service_tag", None),
            "serial_number": getattr(item, "serial_number", None),
            "rack": getattr(item, "rack", None),
            "sala_tecnica": getattr(item, "sala_tecnica", None),
            "ap_name": getattr(item, "ap_name", None),
            "ap_model": getattr(item, "ap_model", None),
            "switches": getattr(item, "switches", None),
            "grupo": getattr(item, "grupo", None),
            "__raw_obj__": item,
        })
    return normalized

# Mapeamento de nomes para os modelos de equipamento
MODEL_MAP = {
    'switches': Switches,
    'accesspoint': AccessPoint,
    'seguranca': Seguranca,
    'aci': Aci,
    'arista': Arista,
    'corporativo': Corporativo,
    'engenharia': Engenharia,
    'portas': Portas,
}

# --- VIEWS DO INVENTÁRIO (CORRIGIDAS) ---

@login_required
def equipment_list(request):
    localizacoes = Localizacao.objects.all()
    localizacoes_com_contagem = []

    for local in localizacoes:
        tipos_encontrados = set()
        for name, model in MODEL_MAP.items():
            if model.objects.filter(localizacao=local).exists():
                tipos_encontrados.add(model)
        count = len(tipos_encontrados)
        localizacoes_com_contagem.append({'local': local, 'contagem': count})

    context = {'localizacoes_com_contagem': localizacoes_com_contagem}
    return render(request, 'network/equipment_list.html', context)


# network/views.py
@login_required
def equipment_group_list(request, location_name, group_name, subgroup_name=None):
    key = group_name.lower()
    model = MODEL_MAP.get(key)
    if not model:
        raise Http404("Tipo de equipamento não encontrado.")

    localizacao_obj = get_object_or_404(Localizacao, nome__iexact=location_name)

    equipment_list = model.objects.filter(localizacao=localizacao_obj).exclude(status='estoque')

    if subgroup_name:
        equipment_list = equipment_list.filter(grupo=subgroup_name)

    if hasattr(model, 'hostname'):
        equipment_list = equipment_list.order_by('hostname')
    else:
        equipment_list = equipment_list.order_by('id')

    csvs = CsvLocal.objects.filter(localizacao=localizacao_obj).order_by('-criado_em')

    context = {
        'location_name': location_name,
        'local_id': localizacao_obj.id,
        'local': localizacao_obj,
        'equipment_list': equipment_list,
        'group_name': group_name,
        'subgroup_name': subgroup_name,
        'has_csv': csvs.exists(),
        'csvs': csvs,
        'last_csv': csvs.first(),  # mais recente
    }

    return render(request, 'network/equipment_group_list.html', context)


# network/views.py

@login_required
def equipment_detail(request, location_name, group_name, item_id): # <-- MUDANÇA AQUI
    model = MODEL_MAP.get(group_name.lower())
    if not model:
        raise Http404("Tipo de equipamento não encontrado.")

    # Busca garantindo que o item pertence à localização correta
    localizacao_obj = get_object_or_404(Localizacao, nome__iexact=location_name)
    equipment = get_object_or_404(model, id=item_id, localizacao=localizacao_obj)
    
    context = {
        'equipment': equipment,
        'item_type': group_name.lower(), # Usa o group_name que já veio da URL
        'location_name': location_name,  # Passa a localização para o template
    }
    return render(request, 'network/equipment_detail.html', context)


@csrf_exempt
def generate_report(request):
    if request.method == 'POST':
        return JsonResponse({'report': "Relatório simulado do Gemini: Tudo OK!"})
    return JsonResponse({'error': 'Método não permitido.'}, status=405)


# --- RESTANTE DAS VIEWS (SEM ALTERAÇÃO) ---

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Conta criada para {username}! Aguarde a aprovação do administrador.')
            return redirect('login')
    else:
        form = UserRegistrationForm()
    return render(request, 'network/register.html', {'form': form})


@login_required
def lista_chamados(request):
    chamados = Chamado.objects.all().order_by('-data_abertura')
    query = request.GET.get('q')
    if query:
        chamados = chamados.filter(
            Q(titulo__icontains=query) | 
            Q(id_chamado_externo__icontains=query) |
            Q(solicitante__username__icontains=query)
        ).distinct()
    context = {'chamados': chamados, 'query': query or ''}
    return render(request, 'network/lista_chamados.html', context)


@login_required
def abrir_chamado(request):
    if request.method == 'POST':
        form = ChamadoForm(request.POST)
        if form.is_valid():
            chamado = form.save(commit=False)
            chamado.solicitante = request.user
            chamado.save()
            messages.success(request, 'Chamado aberto com sucesso!')
            return redirect('lista_chamados')
    else:
        form = ChamadoForm()
    return render(request, 'network/abrir_chamado.html', {'form': form})


@login_required
def detalhe_chamado(request, chamado_id):
    chamado = get_object_or_404(Chamado, id=chamado_id)
    form_atualizacao = AtualizacaoChamadoForm()
    form_update = ChamadoUpdateForm(instance=chamado)
    context = {
        'chamado': chamado,
        'atualizacoes': chamado.atualizacoes.all(),
        'form_atualizacao': form_atualizacao,
        'form_update': form_update,
    }
    return render(request, 'network/detalhe_chamado.html', context)


@login_required
def dashboard_view(request):
    context = {'total_chamados': Chamado.objects.count()}
    return render(request, 'network/dashboard.html', context)


@login_required
def lista_usuarios_chat(request):
    usuarios = User.objects.exclude(username=request.user.username)
    return render(request, 'network/lista_usuarios_chat.html', {'usuarios': usuarios})


@login_required
def chat_privado(request, nome_de_usuario):
    outro_usuario = get_object_or_404(User, username=nome_de_usuario)
    nomes_ordenados = sorted([request.user.username, outro_usuario.username])
    room_name = f'privado_{nomes_ordenados[0]}_{nomes_ordenados[1]}'
    sala_de_chat, created = SalaDeChat.objects.get_or_create(nome=room_name)
    mensagens = MensagemDeChat.objects.filter(sala=sala_de_chat).order_by('data_criacao')[:50]
    context = {
        'outro_usuario': outro_usuario,
        'room_name': room_name,
        'mensagens': mensagens,
    }
    return render(request, 'network/chat_privado.html', context)


@login_required
def copiloto_view(request):
    return render(request, 'network/copiloto.html')

# Permissão: só usuários aprovados podem gerenciar inventário
def tecnico_aprovado(user):
    return hasattr(user, 'userprofile') and user.userprofile.aprovado

@login_required
@user_passes_test(tecnico_aprovado, login_url='login')
def equipment_create(request, location_name, group_name):
    localizacao = get_object_or_404(Localizacao, nome__iexact=location_name)
    model = MODEL_MAP.get(group_name.lower())
    if not model:
        raise Http404("Tipo de equipamento não encontrado.")

    FormClass = get_equipment_form(model)
    
    if request.method == 'POST':
        form = FormClass(request.POST)
        if form.is_valid():
            equipment = form.save(commit=False)
            equipment.localizacao = localizacao
            equipment.save()
            messages.success(request, f'{model.__name__} adicionado com sucesso!')
            return redirect('equipment_group_list', location_name=location_name, group_name=group_name)
    else:
        form = FormClass()

    context = {
        'form': form,
        'location_name': location_name,
        'group_name': group_name,
        'action': 'Adicionar',
        'model_name': model.__name__,
    }
    return render(request, 'network/equipment_form.html', context)


# network/views.py

@login_required
@user_passes_test(tecnico_aprovado, login_url='login')
def equipment_update(request, location_name, group_name, item_id):
    model = MODEL_MAP.get(group_name.lower())
    if not model:
        raise Http404("Tipo de equipamento não encontrado.")

    equipment = get_object_or_404(model, id=item_id)
    # Guarda o status original para comparar depois
    status_anterior = equipment.get_status_display() # Pega o texto legível (ex: "Ativo")
    valor_status_anterior = equipment.status # Pega o valor do banco (ex: "ativo")
    
    FormClass = get_equipment_form(model)

    if request.method == 'POST':
        form = FormClass(request.POST, instance=equipment)
        if form.is_valid():
            saved_equipment = form.save()
            status_novo = saved_equipment.get_status_display() # Pega o texto legível
            valor_status_novo = saved_equipment.status # Pega o valor do banco
            
            # Compara o status antes e depois de salvar para registrar a movimentação
            if valor_status_novo != valor_status_anterior:
                tipo_movimentacao = None
                observacao = ''
                
                # Cenário 1: Saída do estoque
                if valor_status_anterior == 'estoque' and valor_status_novo in ['ativo', 'em_manutencao']:
                    tipo_movimentacao = 'saida'
                    observacao = f'Movido do estoque para uso no site {saved_equipment.localizacao.nome if saved_equipment.localizacao else "N/A"}.'
                
                # Cenário 2: Entrada para o estoque
                elif valor_status_anterior in ['ativo', 'em_manutencao'] and valor_status_novo == 'estoque':
                    tipo_movimentacao = 'entrada'
                    observacao = 'Movido de um site para o estoque.'

                # --- CORREÇÃO ADICIONADA ---
                # Cenário 3: Qualquer outra mudança é um "Ajuste" (Ativo -> Manutenção, Ativo -> Descartado, etc.)
                else:
                    tipo_movimentacao = 'ajuste'
                    observacao = f'Status alterado de "{status_anterior}" para "{status_novo}".'
                # --- FIM DA CORREÇÃO ---

                # Se um dos cenários acima ocorreu, cria o registro no relatório
                if tipo_movimentacao:
                    MovimentacaoEstoque.objects.create(
                        tipo=tipo_movimentacao,
                        equipamento_tipo=group_name,
                        equipamento_id=item_id,
                        # Adicione os campos do equipamento que você quer registrar na movimentação
                        modelo=equipment.modelo,
                        serial_number=equipment.serial_number,
                        hostname=equipment.hostname,
                        status_anterior=status_anterior,
                        status_novo=status_novo,
                        localizacao=form.cleaned_data['localizacao'],
                        observacoes=observacao,
                        tecnico=request.user
)



            messages.success(request, f'{model.__name__} "{saved_equipment}" atualizado com sucesso!')

            if saved_equipment.status == 'estoque' and saved_equipment.localizacao is not None:
                saved_equipment.localizacao = None
                saved_equipment.save()

            if location_name == 'Estoque':
                return redirect('estoque_lista')

            if hasattr(saved_equipment, 'grupo') and saved_equipment.grupo:
                return redirect('equipment_subgroup_list',
                                location_name=location_name,
                                group_name=group_name,
                                subgroup_name=saved_equipment.grupo)

            return redirect('equipment_group_list',
                            location_name=location_name,
                            group_name=group_name)

    else:
        form = FormClass(instance=equipment)

    context = {
        'form': form,
        'location_name': location_name,
        'group_name': group_name,
        'item_id': item_id,
        'action': 'Editar',
        'model_name': model.__name__,
    }
    return render(request, 'network/equipment_form.html', context)

@login_required
@user_passes_test(tecnico_aprovado, login_url='login')
def equipment_delete(request, location_name, group_name, item_id):
    localizacao = get_object_or_404(Localizacao, nome__iexact=location_name)
    model = MODEL_MAP.get(group_name.lower())
    if not model:
        raise Http404("Tipo de equipamento não encontrado.")
    
    equipment = get_object_or_404(model, id=item_id, localizacao=localizacao)
    
    if request.method == 'POST':
        equipment.delete()
        messages.success(request, f'{model.__name__} excluído com sucesso!')
        return redirect('equipment_group_list', location_name=location_name, group_name=group_name)
    
    context = {
        'equipment': equipment,
        'location_name': location_name,
        'group_name': group_name,
        'model_name': model.__name__,
    }
    return render(request, 'network/equipment_confirm_delete.html', context)

@login_required
def estoque_lista(request):
    """Lista equipamentos em estoque com filtros"""
    query = request.GET.get('q', '')
    tipo_filtro = request.GET.get('tipo', '')
    modelo_filtro = request.GET.get('modelo', '')
    
    equipamentos_estoque = []
    
    # Define quais tipos buscar
    tipos_a_buscar = [tipo_filtro] if tipo_filtro else MODEL_MAP.keys()
    
    for name in tipos_a_buscar:
        model = MODEL_MAP.get(name)
        if model and hasattr(model, 'status'):
            queryset = model.objects.filter(status='estoque')
            
            # Aplica filtros
            if query:
                queryset = queryset.filter(
                    Q(hostname__icontains=query) |
                    Q(modelo__icontains=query) |
                    Q(serial_number__icontains=query)
                )
            if modelo_filtro:
                queryset = queryset.filter(modelo__icontains=modelo_filtro)
            
            for item in queryset:
                equipamentos_estoque.append({
                    'tipo': name,
                    'objeto': item,
                    'model_name': model.__name__
                })
    
    # Ordena
    equipamentos_estoque.sort(key=lambda x: (x['tipo'], x['objeto'].hostname or ''))
    
    # Tipos únicos para o dropdown
    tipos_unicos = sorted(MODEL_MAP.keys())
    
    context = {
        'equipamentos_estoque': equipamentos_estoque,
        'query': query,
        'tipo_filtro': tipo_filtro,
        'modelo_filtro': modelo_filtro,
        'tipos_unicos': tipos_unicos,
        'todos_tipos': tipos_unicos,
    }
    return render(request, 'network/estoque_lista.html', context)

@login_required
@user_passes_test(tecnico_aprovado)
@csrf_exempt
def mover_para_uso(request, tipo, equip_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)
    
    try:
        model = MODEL_MAP.get(tipo.lower())
        if not model:
            return JsonResponse({'error': 'Tipo de equipamento inválido'}, status=400)
        
        equip = model.objects.get(id=equip_id, status='estoque')
        
        # Salva dados antes da alteração
        status_anterior = equip.status
        equip.status = 'ativo'
        equip.save()
        
        # Registra movimentação
        MovimentacaoEstoque.objects.create(
            tipo='saida',
            equipamento_tipo=tipo.lower(),
            equipamento_id=equip_id,
            modelo=equip.modelo,
            serial_number=equip.serial_number,
            hostname=equip.hostname,
            status_anterior=status_anterior,
            status_novo='ativo',
            tecnico=request.user,
            observacoes=f'Movido para uso via interface de estoque'
        )
        
        return JsonResponse({'success': True})
    except model.DoesNotExist:
        return JsonResponse({'error': 'Equipamento não encontrado ou não está em estoque'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
    

@login_required
def relatorio_movimentacao(request):
    """Relatório completo de movimentações de estoque"""
    movimentacoes = MovimentacaoEstoque.objects.select_related('tecnico', 'localizacao', 'chamado_relacionado')
    
    # Filtros
    tipo_filtro = request.GET.get('tipo_mov')
    data_inicio = request.GET.get('data_inicio')
    data_fim = request.GET.get('data_fim')
    tecnico_filtro = request.GET.get('tecnico')
    equipamento_tipo_filtro = request.GET.get('equip_tipo')
    
    if tipo_filtro:
        movimentacoes = movimentacoes.filter(tipo=tipo_filtro)
    if data_inicio:
        movimentacoes = movimentacoes.filter(data_criacao__gte=data_inicio)
    if data_fim:
        movimentacoes = movimentacoes.filter(data_criacao__lte=f"{data_fim} 23:59:59")
    if tecnico_filtro:
        movimentacoes = movimentacoes.filter(tecnico_id=tecnico_filtro)
    if equipamento_tipo_filtro:
        movimentacoes = movimentacoes.filter(equipamento_tipo=equipamento_tipo_filtro)
    
    # Ordenação
    movimentacoes = movimentacoes.order_by('-data_criacao')
    
    # Dados para filtros
    tecnicos = User.objects.filter(
        id__in=MovimentacaoEstoque.objects.values_list('tecnico_id', flat=True).distinct()
    ).order_by('username')
    
    context = {
        'movimentacoes': movimentacoes,
        'tipo_filtro': tipo_filtro,
        'data_inicio': data_inicio,
        'data_fim': data_fim,
        'tecnico_filtro': tecnico_filtro,
        'equipamento_tipo_filtro': equipamento_tipo_filtro,
        'tecnicos': tecnicos,
        'tipos_movimentacao': MovimentacaoEstoque.TIPO_MOVIMENTACAO,
        'tipos_equipamento': sorted(MODEL_MAP.keys()),
    }
    return render(request, 'network/relatorio_movimentacao.html', context)


@login_required
def exportar_relatorio_csv(request):
    """Exporta relatório de movimentação para CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="relatorio_estoque_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Data', 'Tipo', 'Equipamento Tipo', 'Hostname', 'Modelo', 'Serial', 
        'Status Anterior', 'Status Novo', 'Técnico', 'Chamado', 'Localização', 'Observações'
    ])
    
    movimentacoes = MovimentacaoEstoque.objects.select_related('tecnico', 'chamado_relacionado', 'localizacao')
    
    # Aplicar os mesmos filtros da view de relatório
    tipo_filtro = request.GET.get('tipo_mov')
    data_inicio = request.GET.get('data_inicio')
    data_fim = request.GET.get('data_fim')
    tecnico_filtro = request.GET.get('tecnico')
    equipamento_tipo_filtro = request.GET.get('equip_tipo')
    
    if tipo_filtro:
        movimentacoes = movimentacoes.filter(tipo=tipo_filtro)
    if data_inicio:
        movimentacoes = movimentacoes.filter(data_criacao__gte=data_inicio)
    if data_fim:
        movimentacoes = movimentacoes.filter(data_criacao__lte=f"{data_fim} 23:59:59")
    if tecnico_filtro:
        movimentacoes = movimentacoes.filter(tecnico_id=tecnico_filtro)
    if equipamento_tipo_filtro:
        movimentacoes = movimentacoes.filter(equipamento_tipo=equipamento_tipo_filtro)
    
    for mov in movimentacoes.order_by('-data_criacao'):
        writer.writerow([
            mov.data_criacao.strftime('%d/%m/%Y %H:%M'),
            mov.get_tipo_display(),
            mov.equipamento_tipo,
            mov.hostname or 'N/A',
            mov.modelo or 'N/A',
            mov.serial_number or 'N/A',
            mov.status_anterior or 'N/A',
            mov.status_novo,
            mov.tecnico.username,
            mov.chamado_relacionado.id if mov.chamado_relacionado else 'N/A',
            mov.localizacao.nome if mov.localizacao else 'N/A',
            mov.observacoes or 'N/A'
        ])
    
    return response

# network/views.py

from django.db.models import Count, Q

@login_required
def estoque_dashboard(request):
    """Dashboard aprimorado de estoque vs uso, com filtros de localização."""
    
    filtro_local_nome = request.GET.get('localizacao')
    
    # 1. Preparar dados
    tipos = sorted(MODEL_MAP.keys())
    status_choices = ['ativo', 'estoque', 'em_manutencao', 'descartado']
    
    # Dicionários para armazenar os totais
    dados_por_tipo = {tipo: {status: 0 for status in status_choices} for tipo in tipos}
    status_totals = {status: 0 for status in status_choices}
    location_totals = {}
    
    # 2. Consultas otimizadas por tipo de equipamento
    for tipo in tipos:
        model = MODEL_MAP.get(tipo)
        if not hasattr(model, 'status'):
            continue

        queryset = model.objects.all()
        
        # Aplica o filtro de localização, se um for selecionado
        if filtro_local_nome and filtro_local_nome != 'all':
            queryset = queryset.filter(localizacao__nome=filtro_local_nome)

        # Agrega as contagens por status em uma única consulta
        counts = queryset.values('status').annotate(total=Count('status'))
        
        for item in counts:
            if item['status'] in status_choices:
                dados_por_tipo[tipo][item['status']] = item['total']
                # Acumula os totais gerais (KPIs) com base no filtro
                status_totals[item['status']] += item['total']

    # Calcula os totais de equipamentos por localização (sempre sobre todos os dados 'ativos')
    for tipo in tipos:
        model = MODEL_MAP.get(tipo)
        if hasattr(model, 'status'):
            loc_counts = model.objects.filter(status='ativo').values('localizacao__nome').annotate(total=Count('id'))
            for lc in loc_counts:
                loc_name = lc.get('localizacao__nome')
                if loc_name:
                    location_totals[loc_name] = location_totals.get(loc_name, 0) + lc['total']

    total_geral = sum(status_totals.values())

    # 3. Formatar dados para o Chart.js (exatamente como o template espera)
    dist_total_labels = ['Em Uso', 'Em Estoque', 'Em Manutenção', 'Descartado']
    dist_total_data = [
        status_totals['ativo'],
        status_totals['estoque'],
        status_totals['em_manutencao'],
        status_totals['descartado']
    ]

    bar_labels = [t.capitalize() for t in tipos]
    bar_data_ativo = [dados_por_tipo[t]['ativo'] for t in tipos]
    bar_data_estoque = [dados_por_tipo[t]['estoque'] for t in tipos]
    bar_data_manutencao = [dados_por_tipo[t]['em_manutencao'] for t in tipos]
    bar_data_descartado = [dados_por_tipo[t]['descartado'] for t in tipos]
    
    loc_labels = list(location_totals.keys())
    loc_data = list(location_totals.values())
    
    context = {
        'total_geral': total_geral,
        'total_ativo': status_totals['ativo'],
        'total_estoque': status_totals['estoque'],
        'total_manutencao': status_totals['em_manutencao'],
        
        'dist_total_labels': dist_total_labels,
        'dist_total_data': dist_total_data,
        
        'bar_labels': bar_labels,
        'bar_data_ativo': bar_data_ativo,
        'bar_data_estoque': bar_data_estoque,
        'bar_data_manutencao': bar_data_manutencao,
        'bar_data_descartado': bar_data_descartado,

        'loc_labels': loc_labels,
        'loc_data': loc_data,
        
        'localizacoes': Localizacao.objects.all().order_by('nome'),
        'localizacao_atual': filtro_local_nome or 'all',
    }
    return render(request, 'network/estoque_dashboard.html', context)

@login_required
@user_passes_test(tecnico_aprovado)
@csrf_exempt
def excluir_equipamento(request, tipo, equip_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)
    
    try:
        model = MODEL_MAP.get(tipo.lower())
        if not model:
            return JsonResponse({'error': 'Tipo de equipamento inválido'}, status=400)
        
        equip = model.objects.get(id=equip_id, status='estoque')
        equip.delete()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


# network/views.py

@login_required
@user_passes_test(tecnico_aprovado)
def adicionar_equipamento_estoque(request, tipo):
    model = MODEL_MAP.get(tipo.lower())
    if not model:
        raise Http404("Tipo de equipamento não encontrado.")
    
    FormClass = get_equipment_form(model)
    
    if request.method == 'POST':
        form = FormClass(request.POST)
        if form.is_valid():
            equipment = form.save(commit=False)
            equipment.status = 'estoque'
            equipment.localizacao = None
            equipment.save()

            # --- CORREÇÃO ADICIONADA ---
            # Registra a entrada do novo item no relatório de movimentação
            MovimentacaoEstoque.objects.create(
                tipo='entrada',
                equipamento_tipo=tipo.lower(),
                equipamento_id=equipment.id,
                hostname=getattr(equipment, 'hostname', None),
                modelo=getattr(equipment, 'modelo', None),
                serial_number=getattr(equipment, 'serial_number', None),
                status_anterior='novo',
                status_novo='estoque',
                tecnico=request.user,
                observacoes=f'Novo equipamento cadastrado no estoque.'
            )
            # --- FIM DA CORREÇÃO ---

            messages.success(request, f'{model.__name__} adicionado ao estoque com sucesso!')
            return redirect('estoque_lista')
    else:
        form = FormClass()
    
    context = {
        'form': form,
        'tipo': tipo,
        'model_name': model.__name__,
    }
    return render(request, 'network/adicionar_equipamento_estoque.html', context)

# ... (outras importações e views) ...

@login_required
def inventario_search_view(request):
    """
    Renderiza a página de busca e responde a requisições AJAX com resultados.
    """
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        query = request.GET.get('q', '').strip()
        location_id = request.GET.get('location', '')
        equip_type = request.GET.get('type', '')

        if not query and not location_id and not equip_type:
            return JsonResponse({'results': []})

        all_results = []
        
        models_to_search = MODEL_MAP.values()
        if equip_type and equip_type in MODEL_MAP:
            models_to_search = [MODEL_MAP[equip_type]]

        # Itera sobre os modelos para buscar os dados de forma inteligente
        for model in set(models_to_search):
            base_filters = Q()
            if location_id:
                base_filters &= Q(localizacao_id=location_id)

            # Constrói o filtro de texto APENAS com os campos que o modelo possui
            text_filters = Q()
            if query:
                # Campos comuns que a maioria dos modelos tem
                if hasattr(model, 'hostname'):
                    text_filters |= Q(hostname__icontains=query)
                if hasattr(model, 'modelo'):
                    text_filters |= Q(modelo__icontains=query)
                if hasattr(model, 'serial_number'):
                    text_filters |= Q(serial_number__icontains=query)
                if hasattr(model, 'ip'):
                    text_filters |= Q(ip__icontains=query)
                
                # Campos específicos (só adiciona o filtro se o campo existir no modelo)
                if hasattr(model, 'name'):
                    text_filters |= Q(name__icontains=query)
                if hasattr(model, 'grupo'):
                    text_filters |= Q(grupo__icontains=query)
            
            # Executa a query para este modelo específico
            queryset = model.objects.filter(base_filters & text_filters)
            all_results.extend(list(queryset))
            
        # Usa sua função helper para normalizar os dados
        normalized_results = normalize_equipment_list(all_results)
        
        for item in normalized_results:
            raw_obj = item.pop('__raw_obj__')
            item['type'] = raw_obj.__class__.__name__.lower()
            # Garante que o objeto tem localização antes de criar a URL
            if hasattr(raw_obj, 'localizacao') and raw_obj.localizacao:
                item['detail_url'] = reverse('equipment_detail', args=[item['type'], item['id']])
            else:
                item['detail_url'] = '#' # URL segura caso não haja localização

        return JsonResponse({'results': normalized_results})

    # Código para a primeira visita (não-AJAX) permanece o mesmo
    context = {
        'locations': Localizacao.objects.all().order_by('nome'),
        'equipment_types': sorted(MODEL_MAP.keys())
    }
    return render(request, 'network/inventario_search.html', context)

@login_required
def sala_de_chat_view(request, usuario_id):
    """
    Mostra a sala de chat entre o usuário logado e outro usuário.
    """
    outro_usuario = get_object_or_404(User, id=usuario_id)
    sala, created = SalaDeChat.objects.get_or_create(
        usuario1=min(request.user.id, outro_usuario.id),
        usuario2=max(request.user.id, outro_usuario.id)
    )

@login_required
def list_equipment_types(request, location_name):
    localizacao_obj = get_object_or_404(Localizacao, nome__iexact=location_name)

    # 🔹 listagem normal
    equipment_type_info = []

    for name, model in sorted(MODEL_MAP.items()):
        queryset = model.objects.filter(localizacao=localizacao_obj)
        if hasattr(model, 'status'):
            queryset = queryset.exclude(status='estoque')

        if queryset.exists():
            info = {'name': name, 'subgroups': []}
            if model == Switches and location_name.lower() == 'jb':
                subgroups = queryset.filter(
                    grupo__isnull=False
                ).values('grupo').annotate(count=Count('id')).order_by('grupo')
                info['subgroups'] = list(subgroups)

            equipment_type_info.append(info)

    csvs = CsvLocal.objects.filter(localizacao=localizacao_obj)

    context = {
    'location_name': location_name,
    'local_id': localizacao_obj.id,
    'local': localizacao_obj,      # 👈 OBRIGATÓRIO pro botão
    'equipment_type_info': equipment_type_info,
    'has_csv': csvs.exists(),      # 👈 precisa ser True
    'csvs': csvs,
    'last_csv': csvs.first(),      # 👈 precisa existir
}
    return render(request, 'network/list_equipment_types.html', context)

def criar_equipamentos_do_csv(csv_obj, localizacao):
    import pandas as pd

    caminho = csv_obj.arquivo.path
    df = pd.read_csv(caminho)

    criados = 0

    for _, row in df.iterrows():
        tipo = str(row.get("tipo", "")).lower().strip()
        hostname = row.get("hostname")
        modelo = row.get("modelo")
        ip = row.get("ip")
        grupo = row.get("grupo")

        model = MODEL_MAP.get(tipo)
        if not model:
            continue

        obj = model.objects.create(
            hostname=hostname,
            modelo=modelo,
            ip=ip,
            grupo=grupo,
            localizacao=localizacao,
            status="ativo"
        )

        criados += 1

    return criados


# network/views.py
@login_required
def detalhe_local(request, local_id):
    local = get_object_or_404(Local, id=local_id)

    csvs = CsvLocal.objects.filter(local=local)   # 👈 tem que filtrar pelo local
    grupos = GrupoEquipamento.objects.filter(local=local)

    return render(request, "network/detalhe_local.html", {
        "local": local,
        "csvs": csvs,
        "grupos": grupos,
    })

# ================================
# CSV POR LOCAL (UPLOAD)
# ================================
@login_required
def upload_csv_por_local(request, local_id):
    local = get_object_or_404(Localizacao, id=local_id)

    if request.method == "POST" and request.FILES.get("arquivo"):
        CsvLocal.objects.create(
            localizacao=local,  # ✅ nome certo do campo
            arquivo=request.FILES["arquivo"],
            nome_exibicao=request.POST.get("nome_exibicao")
        )
        messages.success(request, "CSV enviado com sucesso!")
        return redirect("list_equipment_types", location_name=local.nome)

    return render(request, "network/upload_csv.html", {"local": local})


# ================================
# CRIAR GRUPO A PARTIR DE CSV (MULTI CSV + NOME EDITÁVEL)
# ================================
@login_required
def criar_grupo_por_csv(request, local_id):
    local = get_object_or_404(Localizacao, id=local_id)
    csvs = CsvLocal.objects.filter(localizacao=local)

    if request.method == "POST":
        nome_grupo = request.POST.get("nome_grupo")
        csv_ids = request.POST.getlist("csv_ids")

        if not nome_grupo:
            messages.error(request, "Informe o nome do grupo.")
            return redirect(request.path)

        if not csv_ids:
            messages.error(request, "Selecione pelo menos um CSV.")
            return redirect(request.path)

        total_criados = 0

        for csv_id in csv_ids:
            csv_obj = get_object_or_404(CsvLocal, id=csv_id, localizacao=local)
            caminho_arquivo = csv_obj.arquivo.path

            with open(caminho_arquivo, newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                for row in reader:
                    row_lower = {k.lower(): v for k, v in row.items() if k}

                    hostname = (
                        row_lower.get("hostname")
                        or row_lower.get("host")
                        or row_lower.get("host_name")
                        or row_lower.get("device")
                        or row_lower.get("device_name")
                        or " "
                    )

                    modelo = (
                        row_lower.get("modelo")
                        or row_lower.get("model")
                        or row_lower.get("device")
                        or "Desconhecido"
                    )
                    serial = (
                        row_lower.get("serial")
                        or row_lower.get("serialnumber")
                        or row_lower.get("sn")
                        or ""
                    )
                    rack = (
                        row_lower.get("rack")
                        or row_lower.get("rackname")
                        or ""
                    )
                    sala = (
                        row_lower.get("sala")
                        or row_lower.get("room")
                        or row_lower.get("location")
                        or ""
                    )

                    ip = ( row_lower.get("ip") 
                          
                    )

                    Switches.objects.create(
                        hostname=hostname,
                        modelo=modelo,
                        serial_number=serial,
                        rack=rack,
                        sala_tecnica=sala,
                        ip=ip,
                        grupo=nome_grupo,
                        localizacao=local,
                        status="ativo"
                    )

                    total_criados += 1

        messages.success(request, f"Grupo '{nome_grupo}' criado com {total_criados} equipamentos!")
        return redirect("list_equipment_types", location_name=local.nome)

    return render(request, "network/equipment_group_create_from_csv.html", {
        "local": local,
        "csvs": csvs
    })


# ================================
# EXCLUIR CSV
# ================================
@login_required
def excluir_csv_local(request, csv_id):
    csv_obj = get_object_or_404(CsvLocal, id=csv_id)
    local_id = csv_obj.localizacao.id

    if request.method == "POST":
        csv_obj.arquivo.delete(save=False)
        csv_obj.delete()
        messages.success(request, "CSV removido com sucesso!")
        return redirect("upload_csv_por_local", local_id=local_id)

    return render(request, "network/confirmar_exclusao_csv.html", {
        "csv": csv_obj
    })