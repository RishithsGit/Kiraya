from django.urls import path
from . import views

urlpatterns = [
    # Pages
    path('', views.home, name='home'),
    path('browse/', views.item_list, name='item_list'),
    path('item/<int:pk>/', views.item_detail, name='item_detail'),
    path('item/new/', views.item_create, name='item_create'),
    path('item/<int:pk>/edit/', views.item_edit, name='item_edit'),
    path('item/<int:pk>/delete/', views.item_delete, name='item_delete'),

    # Auth
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('password-reset/', views.password_reset_request, name='password_reset'),
    path('password-reset-confirm/<uidb64>/<token>/', views.password_reset_confirm, name='password_reset_confirm'),
    path('password-change/', views.password_change, name='password_change'),

    # User
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('user/<str:username>/', views.user_public_profile, name='public_profile'),
    path('messages/<int:item_pk>/<str:username>/', views.conversation_detail, name='conversation_detail'),

    # AJAX
    path('ajax/wishlist/<int:pk>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('ajax/message/<int:item_pk>/', views.send_message, name='send_message'),
    path('ajax/search/', views.search_suggestions, name='search_suggestions'),

    # REST API
    path('api/items/', views.ItemListCreateAPI.as_view(), name='api_items'),
    path('api/items/<int:pk>/', views.ItemDetailAPI.as_view(), name='api_item_detail'),
    path('api/categories/', views.CategoryListAPI.as_view(), name='api_categories'),
    path('api/dashboard/stats/', views.api_dashboard_stats, name='api_stats'),
]
