from django.urls import path

from . import views

app_name = 'persons'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('consultar/', views.PersonConsultView.as_view(), name='person-consult'),
    path('crear/', views.PersonCreateView.as_view(), name='person-create'),
    path(
        'modificar/',
        views.PersonModifyView.as_view(),
        name='person-modify',
    ),
    path(
        'modificar/<int:pk>/',
        views.PersonUpdateView.as_view(),
        name='person-update',
    ),
    path(
        'borrar/',
        views.PersonDeleteListView.as_view(),
        name='person-delete-list',
    ),
    path(
        'borrar/<int:pk>/',
        views.PersonDeleteView.as_view(),
        name='person-delete',
    ),
    path(
        'lenguaje-natural/',
        views.NaturalQueryView.as_view(),
        name='natural-query',
    ),
    path('log/', views.ActivityLogListView.as_view(), name='activity-log'),
    path(
        'api/n8n/personas/',
        views.n8n_persons_api,
        name='n8n-persons-api',
    ),
]
