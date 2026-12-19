from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("listado", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="project",
            name="horario",
            field=models.CharField(default="", max_length=200),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="project",
            name="clasificacion",
            field=models.CharField(default="", max_length=200),
            preserve_default=False,
        ),
    ]
