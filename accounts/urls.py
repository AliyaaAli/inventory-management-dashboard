# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html", redirect_authenticated_user=True
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("staff/", views.StaffListView.as_view(), name="staff_list"),
    path("staff/new/", views.StaffCreateView.as_view(), name="staff_create"),
    path("staff/<int:pk>/edit/", views.StaffEditView.as_view(), name="staff_edit"),
    path(
        "staff/<int:pk>/deactivate/",
        views.StaffActiveView.as_view(make_active=False),
        name="staff_deactivate",
    ),
    path(
        "staff/<int:pk>/reactivate/",
        views.StaffActiveView.as_view(make_active=True),
        name="staff_reactivate",
    ),
    path("password/", views.PasswordChangeOwnView.as_view(), name="password_change"),
]
