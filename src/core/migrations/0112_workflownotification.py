from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("core", "0111_merge_20260603_2206")]

    operations = [
        migrations.CreateModel(
            name="WorkflowNotification",
            fields=[
                (
                    "id",
                    models.AutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "direction",
                    models.CharField(
                        choices=[("enter", "Entering"), ("leave", "Leaving")],
                        max_length=5,
                    ),
                ),
                (
                    "template",
                    models.TextField(
                        default=(
                            "<p>Article {{ article_title }} ({{ article_id }}) has moved from "
                            "{{ stage_from }} to {{ stage_to }} in {{ journal_name }}.</p>"
                        ),
                    ),
                ),
                (
                    "element",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="core.workflowelement",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
    ]
