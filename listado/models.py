from django.db import models


class Project(models.Model):
    title = models.CharField(max_length=200)
    horario = models.CharField(max_length=200)
    clasificacion = models.CharField(max_length=200)

    # Keep the fields present in existing database backups.
    image = models.CharField(max_length=100, default="", editable=False)
    descripcion = models.TextField(default="", editable=False)
    category = models.CharField(max_length=200, default="", editable=False)
    duration = models.CharField(max_length=200, default="", editable=False)
    created = models.DateField(auto_now_add=True)
    updated = models.DateField(auto_now=True)
