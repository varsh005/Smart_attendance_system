from django.urls import path
from . import views

app_name = 'students'

urlpatterns = [
    path('', views.student_list, name='list'),
    path('add/', views.student_add, name='add'),
    path('<int:pk>/', views.student_detail, name='detail'),
    path('<int:pk>/edit/', views.student_edit, name='edit'),
    path('<int:pk>/delete/', views.student_delete, name='delete'),
    path('<int:pk>/register-face/', views.register_face, name='register_face'),
    path('<int:pk>/api/capture-sample/', views.api_capture_sample, name='api_capture_sample'),
    path('api/train-model/', views.api_train_model, name='api_train_model'),
]
