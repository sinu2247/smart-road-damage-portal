from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("complaints/", views.complaint_list, name="complaint_list"),
    path("complaints/new/", views.complaint_create, name="complaint_create"),
    path("complaints/<str:complaint_id>/", views.complaint_detail, name="complaint_detail"),
    path("complaints/<str:complaint_id>/edit/", views.complaint_edit, name="complaint_edit"),
    path("complaints/<str:complaint_id>/delete/", views.complaint_delete, name="complaint_delete"),
    path("complaints/<str:complaint_id>/status/", views.update_status, name="update_status"),
]
