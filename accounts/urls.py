from django.urls import path, include
from .views import SignUpView, student_profile, finish_acc_setup, friends_list, send_friend_request,accept_friend_request, decline_friend_request, withdraw_friend_request, remove_friend, find_friends, view_profile


urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("profile/", student_profile, name="student_profile"),
    path("finish-setup/", finish_acc_setup, name="finish_acc_setup"),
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

    path("friends_list/",
         friends_list,
         name="friends_list"),

    path("find_friends/",
         find_friends,
         name="find_friends"),

    path("view-profile/",
         view_profile,
         name="view_profile"),
]
