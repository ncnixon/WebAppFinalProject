from datetime import date, timedelta
from django.utils import timezone
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView
from pages.models import TAProfile
from .forms import CustomUserCreationForm, CustomUserChangeForm, StudentProfileForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .models import StudentProfile, CustomUser, Connection, Block
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from accounts.models import StudentProfile, Connection
from events.models import Event
from django.db.models import Q
from django.utils import timezone

class SignUpView(CreateView):
    form_class = CustomUserCreationForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("finish_acc_setup") #"/registration/finish_acc_setup/" #reverse_lazy("login")

    def form_valid(self, form):
        birthday = form.cleaned_data.get("birthday")

        if birthday:
            today = date.today()
            age = (
                today.year
                - birthday.year
                - ((today.month, today.day) < (birthday.month, birthday.day))
            )

            if age < 16:
                return render(self.request, "registration/age_too_young.html")



        #return render(self.request, "registration/finish_acc_setup.html")

        response = super().form_valid(form)
        login(self.request, self.object)
        return response


@login_required
def view_profile(request):
    return render(request, "registration/view_profile.html")


#only registered users can access profile page
@login_required
# Retrieve an existing profile without creating a new one.
def student_profile(request):
    profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    form = StudentProfileForm(
        request.POST or None,
        instance=profile
    )

    if request.method == "POST":

        if form.is_valid():
            student_profile = form.save(commit=False) #prepare profile without save
            student_profile.user = request.user #assc. profile with logged in user
            student_profile.save() #sqlite save
            form.save_m2m() #saves looking_for field
            messages.success(request, "Your profile was saved successfully!")
            return redirect("student_profile")


    return render(request, "accounts/student_profile.html", {
        "form": form
    })

@login_required
def finish_acc_setup(request):

    if request.method == "POST":
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)

        if form.is_valid():
            stuff = form.save(commit=False)
            stuff.user = request.user
            stuff.save()
            form.save()#_m2m()

            StudentProfile.objects.get_or_create(
                user=request.user,
                defaults={
                    "display_name": request.user.display_name or request.user.username,
                    "major": request.user.major or "",
                    "bio": request.user.bio or "",
                }
            )

            messages.success(request, "Your profile was saved successfully!")
            return redirect("home")
    else:
        #auto populate with existing profile data if available otherwise omit instance
        form = CustomUserChangeForm(instance=request.user)

    return render(request, "registration/finish_acc_setup.html", {"form": form})

@login_required
def friends_list(request):
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    connections = Connection.objects.filter(
    Q(sender=current_profile) | Q(receiver=current_profile),
    status=Connection.Status.ACCEPTED
    )

    friends = []


    for connection in connections:
        if connection.sender == current_profile:
            friend = connection.receiver
        else:
            friend = connection.sender

        friends.append({
            "profile": friend,
            "connection_id": connection.id
        })

    incoming_requests = Connection.objects.filter(
        receiver=current_profile,
        status=Connection.Status.PENDING
    )
    outgoing_requests = Connection.objects.filter(
        sender=current_profile,
        status=Connection.Status.PENDING
    )

    return render(request, "accounts/friends_list.html", {
        "friends": friends,
        "incoming_requests": incoming_requests,
        "outgoing_requests": outgoing_requests
    })


@login_required
@require_POST #prevents friend request from sending by simply visiting URL
def send_friend_request(request, profile_id): #profile_id is user being added
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    target_profile = get_object_or_404( #retrieve added students profile or return a 404.
        StudentProfile,
        id=profile_id
    )

    if current_profile == target_profile:
        messages.error(request, "you cannot send yourself a friend request.")
        return redirect("find_friends")

    #Blocked profile requests = denial
    is_blocked = Block.objects.filter(
        Q(blocker=current_profile, blockee=target_profile) |
        Q(blocker=target_profile, blockee=current_profile)
    ).exists() #will return True if block exists

    if is_blocked:
        messages.error(request, "Unable to send friend request.")
        return redirect("find_friends")

    existing_connection = Connection.objects.filter(
        Q(sender=current_profile, receiver=target_profile) |
        Q(sender=target_profile, receiver=current_profile)
    ).first()

    # Create pending friend request and return to Find Friends
    if existing_connection is None:
        Connection.objects.create(
            sender=current_profile,
            receiver=target_profile,
            status=Connection.Status.PENDING
        )
        messages.success(request, "Friend request sent!")
        return redirect("find_friends")

    #no duplicate requests!
    if existing_connection.status == Connection.Status.PENDING:
        messages.info(request, "A friend request is already pending.")
        return redirect("find_friends")

    if existing_connection.status == Connection.Status.ACCEPTED:
        messages.info(request, "You are already friends.")
        return redirect("find_friends")


    #prevent multiple friend requests if REJECTED less than 7 days old.
    time_elapsed = timezone.now() - existing_connection.updated_at

    if existing_connection.status == Connection.Status.REJECTED and time_elapsed < timedelta(days=7):
        messages.error(request, "Unable to send friend request at this time.")
        return redirect("find_friends")

    if existing_connection.status == Connection.Status.WITHDRAWN and time_elapsed < timedelta(days=1):
        messages.error(request, "Unable to send friend request at this time.")
        return redirect("find_friends")

    if existing_connection.status == Connection.Status.DISCONNECTED and time_elapsed < timedelta(days=7):
        messages.error(request, "Unable to send friend request at this time.")
        return redirect("find_friends")

    existing_connection.sender = current_profile
    existing_connection.receiver = target_profile
    existing_connection.status = Connection.Status.PENDING
    existing_connection.save()

    messages.success(request, "Friend request sent!")
    return redirect("find_friends")


@login_required
@require_POST
def accept_friend_request(request, connection_id):
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    connection = get_object_or_404(
        Connection,
        id=connection_id
    )

    if current_profile != connection.receiver:
        messages.error(request, "Unable to accept friend request.")
        return redirect("friends_list")

    if connection.status != Connection.Status.PENDING:
        messages.error(request, "Unable to accept friend request.")
        return redirect("friends_list")

    is_blocked = Block.objects.filter(
        Q(blocker=connection.sender, blockee=connection.receiver) |
        Q(blocker=connection.receiver, blockee=connection.sender)
    ).exists()

    if is_blocked:
        messages.error(request, "Unable to accept friend request.")
        return redirect("friends_list")

    # change connection status-> save connection-> notify student -> redirect
    connection.status = Connection.Status.ACCEPTED
    connection.save()
    messages.success(request, "friend request accepted!")
    return redirect("friends_list")


#declining friend requests
@login_required
@require_POST

def decline_friend_request(request, connection_id):
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    connection = get_object_or_404(
        Connection,
        id=connection_id
    )

    if current_profile != connection.receiver:
        messages.error(request, "Unable to decline friend request.")
        return redirect("friends_list")

    if connection.status != Connection.Status.PENDING:
        messages.error(request,"Unable to decline friend request.")
        return redirect("friends_list")

    connection.status = Connection.Status.REJECTED
    connection.save()

    messages.success(request, "Friend request declined.")
    return redirect("friends_list")


#withdraw friend request to user
@login_required
@require_POST

def withdraw_friend_request(request, connection_id):
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    connection = get_object_or_404(
        Connection,
        id=connection_id
    )

    if current_profile != connection.sender:
        messages.error(request, "Unable to withdraw friend request.")
        return redirect("friends_list")

    if connection.status != Connection.Status.PENDING:
        messages.error(request, "Unable to withdraw friend request.")
        return redirect("friends_list")

    connection.status = Connection.Status.WITHDRAWN
    connection.save()

    messages.success(request, "Friend request withdrawn.")
    return redirect("friends_list")


@login_required
@require_POST

def remove_friend(request, connection_id):
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    connection = get_object_or_404(
        Connection,
        id=connection_id
    )

    if current_profile != connection.sender and current_profile != connection.receiver:
        messages.error(request, "Unable to remove friend.")
        return redirect("friends_list")

    if connection.status != Connection.Status.ACCEPTED:
        messages.error(request, "Unable to remove friend.")
        return redirect("friends_list")

    connection.status = Connection.Status.DISCONNECTED
    connection.save()

    messages.success(request, "Friend removed.")
    return redirect("friends_list")


@login_required
def find_friends(request):
    current_profile = StudentProfile.objects.filter(
        user=request.user
    ).first()

    if current_profile is None:
        return redirect("student_profile")

    blocked_profiles = Block.objects.filter(
        blocker=current_profile
    ).values_list("blockee_id", flat=True)

    blocked_by_profiles = Block.objects.filter(
        blockee=current_profile
    ).values_list("blocker_id", flat=True)

    students = StudentProfile.objects.exclude(
        id=current_profile.id
    ).exclude(
        id__in=blocked_profiles
    ).exclude(
        id__in=blocked_by_profiles
    ).order_by("display_name")


    for student in students:
        connection = Connection.objects.filter(
            Q(sender=current_profile, receiver=student) |
            Q(sender=student, receiver=current_profile)
        ).first()

        student.relationship_status = "available"

        if connection:
            if connection.status == Connection.Status.ACCEPTED:
                student.relationship_status = "friends"

            elif connection.status == Connection.Status.PENDING:
                student.relationship_status = "pending"

            else:
                time_elapsed = timezone.now() - connection.updated_at

                if connection.status == Connection.Status.WITHDRAWN:
                    if time_elapsed < timedelta(days=1):
                        student.relationship_status = "unavailable"

                elif connection.status in [
                    Connection.Status.REJECTED,
                    Connection.Status.DISCONNECTED
                ]:
                    if time_elapsed < timedelta(days=7):
                        student.relationship_status = "unavailable"

    return render(request, "accounts/find_friends.html", {
        "students": students
    })
