from django.urls import path
from .views import SignUpView, student_profile, friends_list, send_friend_request,accept_friend_request, decline_friend_request, withdraw_friend_request, remove_friend

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("profile/", student_profile, name="student_profile"),
    path("friends_list/", friends_list, name="friends_list"),
    path(
        "friends/send/<int:profile_id>/",
        send_friend_request,
        name="send_friend_request"
    ),
    path(
        "friends/accept/<int:connection_id>/",
        accept_friend_request,
        name="accept_friend_request"
    ),
    path(
        "friends/decline/<int:connection_id>/",
        decline_friend_request,
        name="decline_friend_request"
    ),

    path(
        "friends/withdraw/<int:connection_id>/",
        withdraw_friend_request,
        name="withdraw_friend_request"
    ),

    path(
        "friends/remove/<int:connection_id>/",
        remove_friend,
        name="remove_friend"
    ),
]
