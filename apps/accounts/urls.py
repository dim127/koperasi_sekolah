from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # ========== PUBLIC PAGES ==========
    path('', views.home_view, name='home'),  # ✅ TAMBAH INI - Homepage
    path('login/', views.user_login, name='login'),
    path('register/', views.user_register, name='register'),
    path('logout/', views.user_logout, name='logout'),
    
    # ========== ADMIN ONLY ==========
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/members/', views.member_list, name='member_list'),
    path('admin/members/create/', views.member_create, name='member_create'),
    path('admin/members/<int:pk>/edit/', views.member_edit, name='member_edit'),
    path('admin/members/<int:pk>/delete/', views.member_delete, name='member_delete'),
    path('admin/report/financial/', views.financial_report, name='financial_report'),
    path('admin/report/financial/export/', views.export_financial_excel, name='export_financial_excel'),
]
