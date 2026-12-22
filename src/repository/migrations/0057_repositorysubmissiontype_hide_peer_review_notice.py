from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("repository", "0056_preprintfile_text"),
    ]

    operations = [
        migrations.AddField(
            model_name="repositorysubmissiontype",
            name="hide_peer_review_notice",
            field=models.BooleanField(
                default=False,
                help_text="Hide the peer review statement for this submission type.",
            ),
        ),
    ]
