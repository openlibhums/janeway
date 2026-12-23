import core.model_utils
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("repository", "0056_preprintfile_text"),
    ]

    operations = [
        migrations.AddField(
            model_name="repository",
            name="update_submission",
            field=core.model_utils.JanewayBleachField(
                blank=True,
                default=(
                    "<p>Dear {{ preprint.owner.full_name }},</p>"
                    "<p>Thank you for submitting an update to {{ preprint.title }}. "
                    "Your update is awaiting moderator review.</p>"
                    '<p><a href="{{ url }}">View your pending updates</a>.</p>'
                    "<p>{{ request.repository.name }} Team</p>"
                ),
                help_text="Confirmation email sent to the author when an update is submitted.",
            ),
        ),
        migrations.AddField(
            model_name="historicalrepository",
            name="update_submission",
            field=core.model_utils.JanewayBleachField(
                blank=True,
                default=(
                    "<p>Dear {{ preprint.owner.full_name }},</p>"
                    "<p>Thank you for submitting an update to {{ preprint.title }}. "
                    "Your update is awaiting moderator review.</p>"
                    '<p><a href="{{ url }}">View your pending updates</a>.</p>'
                    "<p>{{ request.repository.name }} Team</p>"
                ),
                help_text="Confirmation email sent to the author when an update is submitted.",
            ),
        ),
    ]
