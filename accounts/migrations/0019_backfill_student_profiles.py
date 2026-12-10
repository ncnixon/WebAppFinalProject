from django.db import migrations


def backfill_student_profiles(apps, schema_editor):
    CustomUser = apps.get_model("accounts", "CustomUser")
    StudentProfile = apps.get_model("accounts", "StudentProfile")

    database = schema_editor.connection.alias

    for user in CustomUser.objects.using(database).filter(
        student_profile__isnull=True
    ):
        StudentProfile.objects.using(database).get_or_create(
            user_id=user.pk,
            defaults={
                "display_name": user.display_name or user.username,
                "major": user.major or "",
                "bio": user.bio or "",
            }
        )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0018_alter_customuser_profile_pic"),
    ]

    operations = [
        migrations.RunPython(
            backfill_student_profiles,
            migrations.RunPython.noop
        ),
    ]
