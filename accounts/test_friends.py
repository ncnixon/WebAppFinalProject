from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from .models import StudentProfile, Connection, Block


class FriendSystemTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user_one = User.objects.create_user(
            username="student_one",
            email="student1@example.com",
            password="testpass123",
            display_name="Student One"
        )

        self.user_two = User.objects.create_user(
            username="student_two",
            email="student2@example.com",
            password="testpass123",
            display_name="Student Two"
        )

        self.profile_one = StudentProfile.objects.create(
            user=self.user_one,
            display_name="Student One"
        )

        self.profile_two = StudentProfile.objects.create(
            user=self.user_two,
            display_name="Student Two"
        )

        self.client.force_login(self.user_one)

    def test_send_friend_request(self):
        response = self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection = Connection.objects.get(
            sender=self.profile_one,
            receiver=self.profile_two
        )

        self.assertEqual(connection.status, Connection.Status.PENDING)
        self.assertEqual(response.status_code, 302)


    def test_accept_friend_request(self):
        connection = Connection.objects.create(
            sender=self.profile_two,
            receiver=self.profile_one,
            status=Connection.Status.PENDING
        )

        response = self.client.post(
            reverse("accept_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.ACCEPTED)
        self.assertEqual(response.status_code, 302)

    def test_decline_friend_request(self):
        connection = Connection.objects.create(
            sender=self.profile_two,
            receiver=self.profile_one,
            status=Connection.Status.PENDING
        )

        response = self.client.post(
            reverse("decline_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.REJECTED)
        self.assertEqual(response.status_code, 302)


    def test_withdraw_friend_request(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.PENDING
        )

        response = self.client.post(
            reverse("withdraw_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.WITHDRAWN)
        self.assertEqual(response.status_code, 302)

    def test_remove_friend(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.ACCEPTED
        )

        response = self.client.post(
            reverse("remove_friend", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.DISCONNECTED)
        self.assertEqual(response.status_code, 302)

    def test_duplicate_friend_request(self):
        Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.PENDING
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection_count = Connection.objects.filter(
            sender=self.profile_one,
            receiver=self.profile_two
        ).count()

        self.assertEqual(connection_count, 1)

    def test_prevent_self_connection(self):
        self.client.post(
            reverse("send_friend_request", args=[self.profile_one.id])
        )

        connection_exists = Connection.objects.filter(
            sender=self.profile_one,
            receiver=self.profile_one
        ).exists()

        self.assertFalse(connection_exists)

    def test_withdrawal_cooldown(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.WITHDRAWN
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.WITHDRAWN)

    def test_expired_withdrawal_cooldown(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.WITHDRAWN
        )

        Connection.objects.filter(id=connection.id).update(
            updated_at=timezone.now() - timedelta(hours=25)
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)


    def test_disconnection_cooldown(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.DISCONNECTED
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection.refresh_from_db()

        self.assertEqual(
            connection.status,
            Connection.Status.DISCONNECTED
        )

    def test_expired_disconnection_cooldown(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.DISCONNECTED
        )

        Connection.objects.filter(id=connection.id).update(
            updated_at=timezone.now() - timedelta(days=8)
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_sender_cannot_accept_request(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.PENDING
        )

        self.client.post(
            reverse("accept_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_receiver_cannot_withdraw_request(self):
        connection = Connection.objects.create(
            sender=self.profile_two,
            receiver=self.profile_one,
            status=Connection.Status.PENDING
        )

        self.client.post(
            reverse("withdraw_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_sender_cannot_decline_request(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.PENDING
        )

        self.client.post(
            reverse("decline_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_unrelated_user_cannot_remove_friend(self):
        User = get_user_model()

        user_three = User.objects.create_user(
            username="student_three",
            password="testpass123",
            display_name="Student Three"
        )

        profile_three = StudentProfile.objects.create(
            user=user_three,
            display_name="Student Three"
        )

        connection = Connection.objects.create(
            sender=self.profile_two,
            receiver=profile_three,
            status=Connection.Status.ACCEPTED
        )

        self.client.post(
            reverse("remove_friend", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.ACCEPTED)

    def test_blocked_user_cannot_send_request(self):
        Block.objects.create(
            blocker=self.profile_two,
            blockee=self.profile_one
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection_exists = Connection.objects.filter(
            sender=self.profile_one,
            receiver=self.profile_two
        ).exists()

        self.assertFalse(connection_exists)

    def test_blocker_cannot_send_request(self):
        Block.objects.create(
            blocker=self.profile_one,
            blockee=self.profile_two
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection_exists = Connection.objects.filter(
            sender=self.profile_one,
            receiver=self.profile_two
        ).exists()

        self.assertFalse(connection_exists)

    def test_blocked_request_cannot_be_accepted(self):
        connection = Connection.objects.create(
            sender=self.profile_two,
            receiver=self.profile_one,
            status=Connection.Status.PENDING
        )

        Block.objects.create(
            blocker=self.profile_two,
            blockee=self.profile_one
        )

        self.client.post(
            reverse("accept_friend_request", args=[connection.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_rejection_cooldown(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.REJECTED
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.REJECTED)

    def test_expired_rejection_cooldown(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.REJECTED
        )

        Connection.objects.filter(id=connection.id).update(
            updated_at=timezone.now() - timedelta(days=8)
        )

        self.client.post(
            reverse("send_friend_request", args=[self.profile_two.id])
        )

        connection.refresh_from_db()

        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_friend_actions_require_post(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.PENDING
        )

        urls = [
            reverse("send_friend_request", args=[self.profile_two.id]),
            reverse("accept_friend_request", args=[connection.id]),
            reverse("decline_friend_request", args=[connection.id]),
            reverse("withdraw_friend_request", args=[connection.id]),
            reverse("remove_friend", args=[connection.id])
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 405)

        connection.refresh_from_db()
        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_friend_actions_require_login(self):
        connection = Connection.objects.create(
            sender=self.profile_one,
            receiver=self.profile_two,
            status=Connection.Status.PENDING
        )

        self.client.logout()

        urls = [
            reverse("send_friend_request", args=[self.profile_two.id]),
            reverse("accept_friend_request", args=[connection.id]),
            reverse("decline_friend_request", args=[connection.id]),
            reverse("withdraw_friend_request", args=[connection.id]),
            reverse("remove_friend", args=[connection.id])
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.post(url)

                self.assertEqual(response.status_code, 302)
                self.assertIn("login", response.url)

        connection.refresh_from_db()
        self.assertEqual(connection.status, Connection.Status.PENDING)
