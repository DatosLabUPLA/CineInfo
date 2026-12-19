# CineInfo!

`main` ejecuta el proyecto Django `webpersonal` con las páginas del fork. El despliegue de origen de DatosLab usa la entrada `cineinfo.wsgi` y tiene su propia [rama de migración y guía de Docker](https://github.com/DatosLabUPLA/CineInfo/blob/migracion/docker-legacy/MIGRACION.md).

## Probar el fork con un respaldo

Con Python 3.5.2 y un entorno virtual activo, verifica el SHA-256 contra `SHA256.txt`. En PowerShell, apunta `$backup` al archivo privado `db.sqlite3` del respaldo del fork. La aplicación usa una copia de trabajo y un archivo aparte con la clave de `webpersonal`.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath $backup
$env:WEBPERSONAL_SECRET_FILE = Join-Path $env:LOCALAPPDATA 'DatosLab\CineInfo\webpersonal-secret-key'
$env:WEBPERSONAL_DB_PATH = Join-Path $env:LOCALAPPDATA 'DatosLab\CineInfo\webpersonal-working.sqlite3'
if (Test-Path -LiteralPath $env:WEBPERSONAL_DB_PATH) { throw "Ya existe la copia de trabajo" }
Copy-Item -LiteralPath $backup -Destination $env:WEBPERSONAL_DB_PATH
(Get-Item -LiteralPath $env:WEBPERSONAL_DB_PATH).IsReadOnly = $false
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate --noinput
python manage.py runserver 127.0.0.1:8000
```

Abre [la portada local](http://127.0.0.1:8000/) o [el administrador](http://127.0.0.1:8000/admin/). La migración de `listado` conserva las columnas previas y agrega `horario` y `clasificacion`. Para una base vacía, usa una ruta nueva y ejecuta `migrate` sin copiar el respaldo.
