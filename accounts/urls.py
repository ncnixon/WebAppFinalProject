from django.urls import path
from .views import SignUpView, student_profile, friends_list

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("profile/", student_profile, name="student_profile"),
    path("friends_list/", friends_list, name="friends_list"),
]
