from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [

    # ===============================
    # ROTAS PRINCIPAIS (dashboard, auth)
    # ===============================
    path('', views.dashboard_view, name='home'),
    path('dashboard/', views.dashboard_view, name='dashboard'),

    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='network/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='network/logout.html'), name='logout'),

    # ===============================
    # MÓDULO DE CHAMADOS
    # ===============================
    path('chamados/', views.lista_chamados, name='lista_chamados'),
    path('chamados/abrir/', views.abrir_chamado, name='abrir_chamado'),
    path('chamados/<int:chamado_id>/', views.detalhe_chamado, name='detalhe_chamado'),

    # ===============================
    # CSV POR LOCAL (SEMPRE ANTES DAS ROTAS GENÉRICAS)
    # ===============================
    path('csv/excluir/<int:csv_id>/', views.excluir_csv_local, name='excluir_csv_local'),
    path('csv/local/<int:local_id>/', views.upload_csv_por_local, name='upload_csv_por_local'),
    path('inventory/<int:local_id>/criar-grupo-por-csv/', views.criar_grupo_por_csv, name='criar_grupo_por_csv'),

    # ===============================
    # CHAT
    # ===============================
    path('chat/', views.lista_usuarios_chat, name='lista_usuarios_chat'),
    path('chat/<int:usuario_id>/', views.sala_de_chat_view, name='sala_de_chat'),

    # ===============================
    # COPILOTO
    # ===============================
    path('copiloto/', views.copiloto_view, name='copiloto'),

    # ===============================
    # RELATÓRIOS
    # ===============================
    path('generate_report/', views.generate_report, name='generate_report'),

    # ===============================
    # DETALHE DE EQUIPAMENTO (GENÉRICO)
    # ===============================
    path('detail/<str:item_type>/<int:item_id>/', views.equipment_detail, name='equipment_detail'),

    # ===============================
    # INVENTÁRIO – BUSCA (ANTES DE TUDO)
    # ===============================
    path('inventory/search/', views.inventario_search_view, name='inventario_search'),

    # ===============================
    # INVENTÁRIO – CRUD (ANTES DAS ROTAS GENÉRICAS)
    # ===============================
    path('inventory/<str:location_name>/<str:group_name>/add/', views.equipment_create, name='equipment_add'),
    path('inventory/<str:location_name>/<str:group_name>/<int:item_id>/edit/', views.equipment_update, name='equipment_edit'),
    path('inventory/<str:location_name>/<str:group_name>/<int:item_id>/delete/', views.equipment_delete, name='equipment_delete'),

    # ===============================
    # INVENTÁRIO – ROTAS ESPECÍFICAS
    # ===============================
    path(
        'inventory/<str:location_name>/<str:group_name>/<str:subgroup_name>/',
        views.equipment_group_list,
        name='equipment_subgroup_list'
    ),

    # ===============================
    # INVENTÁRIO – ROTAS GENÉRICAS (SEMPRE POR ÚLTIMO)
    # ===============================
    path(
        'inventory/<str:location_name>/<str:group_name>/',
        views.equipment_group_list,
        name='equipment_group_list'
    ),

    path("inventory/<int:local_id>/criar-grupo-por-csv/", views.criar_grupo_por_csv, name="criar_grupo_por_csv"),

    path(
        'inventory/<str:location_name>/',
        views.list_equipment_types,
        name='list_equipment_types'
    ),

    path('inventory/', views.equipment_list, name='equipment_list'),

    # ===============================
    # ESTOQUE
    # ===============================
    path('estoque/', views.estoque_lista, name='estoque_lista'),
    path('estoque/dashboard/', views.estoque_dashboard, name='estoque_dashboard'),
    path('estoque/mover-para-uso/<str:tipo>/<int:equip_id>/', views.mover_para_uso, name='mover_para_uso'),
    path('estoque/excluir/<str:tipo>/<int:equip_id>/', views.excluir_equipamento, name='excluir_equipamento'),
    path('estoque/adicionar/<str:tipo>/', views.adicionar_equipamento_estoque, name='adicionar_equipamento_estoque'),

    # ===============================
    # RELATÓRIOS DE ESTOQUE
    # ===============================
    path('estoque/relatorio/', views.relatorio_movimentacao, name='relatorio_movimentacao'),
    path('estoque/relatorio/exportar-csv/', views.exportar_relatorio_csv, name='exportar_relatorio_csv'),
    path(
    'inventory/<int:local_id>/criar-grupo-por-csv/<int:csv_id>/',
    views.criar_grupo_por_csv,
    name='criar_grupo_por_csv'
),

    path("csv/local/<int:local_id>/", views.upload_csv_por_local, name="upload_csv_por_local"),
    path("inventory/<int:local_id>/criar-grupo-por-csv/", views.criar_grupo_por_csv, name="criar_grupo_por_csv"),
    path("csv/excluir/<int:csv_id>/", views.excluir_csv_local, name="excluir_csv_local"),

]