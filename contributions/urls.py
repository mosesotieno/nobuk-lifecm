from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'contributions'

urlpatterns = [
    # Authentication
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    
    # Profile Management
    path('profile/', views.profile, name='profile'),
    path('profile/update/', views.profile_update, name='profile-update'),
    path('profile/change-password/', views.change_password, name='change-password'),
    
    # Main pages
    path('', views.index, name='index'),
    
    # Members
    path('member/', views.MemberListView.as_view(), name='member-list'),
    path('member/add/', views.MemberCreateView.as_view(), name='member-add'),
    path('member/<int:pk>/contributions/add/', views.add_contribution_for_member, name='add-contribution-for-member'),
    
    # Events
    path('events/', views.EventListView.as_view(), name='event-list'),
    path('events/add/', views.EventCreateView.as_view(), name='event-add'),
    
    # Contributions
    path('contributions/', views.ContributionListView.as_view(), name='contribution-list'),
    path('contributions/add/', views.ContributionCreateView.as_view(), name='contribution-add'),
    path('contributions/<int:pk>/', views.ContributionDetailView.as_view(), name='contribution-detail'),
    path('contributions/<int:pk>/edit/', views.ContributionUpdateView.as_view(), name='contribution-edit'),
    path('contributions/<int:pk>/delete/', views.ContributionDeleteView.as_view(), name='contribution-delete'),
    path('export/excel/', views.export_contributions_excel, name='export-excel'),
    path('export/pdf/', views.export_contributions_pdf, name='export-pdf'),
]