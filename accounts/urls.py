from django.urls import path, include
from .views import SignUpView, student_profile, finish_acc_setup, friends_list, send_friend_request,accept_friend_request, decline_friend_request, withdraw_friend_request, remove_friend


urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("profile/", student_profile, name="student_profile"),
    path("finish-setup/", finish_acc_setup, name="finish_acc_setup"),
]
