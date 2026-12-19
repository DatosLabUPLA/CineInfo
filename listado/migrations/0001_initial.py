from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("image", models.CharField(default="", editable=False, max_length=100)),
                ("descripcion", models.TextField(default="", editable=False)),
                ("category", models.CharField(default="", editable=False, max_length=200)),
                ("duration", models.CharField(default="", editable=False, max_length=200)),
                ("created", models.DateField(auto_now_add=True)),
                ("updated", models.DateField(auto_now=True)),
            ],
        ),
    ]
