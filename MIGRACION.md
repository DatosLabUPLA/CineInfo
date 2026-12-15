# CineInfo legacy

## Inventario del 14 de diciembre de 2026

La rama local `migracion/docker-legacy` parte de `a1d354a` de [DatosLabUPLA/CineInfo](https://github.com/DatosLabUPLA/CineInfo). El despliegue de `cineinfo.datoslab.cl` reside en `/home/cineinfo/cineinfo/public_html` del host `142.93.206.11`. El origen Git sigue siendo `Diegostastico/CineInfo-` en `master`, commit `99120ed2e6e501c62a2dfc034464bc2deb2c1e8a`. El árbol `13229a13dbbe3ee87fa7534d789c6fef293c8652` coincide con el ancestro del fork. La inspección por SSH reportó cero archivos versionados modificados, cero archivos sin seguimiento o ignorados y ningún enlace simbólico en el árbol de la aplicación.

El vhost `/etc/apache2/sites-enabled/cineinfo.datoslab.cl.conf` sirve 119 archivos estáticos desde `static/`, usa `cineinfo/wsgi.py` y el virtualenv `/home/cineinfo/cineinfo/cineinfoenv`. Redirige HTTP a HTTPS y usa certificados Let's Encrypt del servidor. El despliegue Django contiene las aplicaciones integradas de administración, autenticación, sesiones y estáticos. Su URLconf registra `/admin/`, por lo que la raíz devuelve 404. No se identificaron integraciones de correo o API ni un directorio de subidas en este despliegue. Los archivos agregados en el fork para `webpersonal`, `core` y `listado` corresponden a otro punto de entrada. Se conservan en el checkout. La imagen selecciona explícitamente `cineinfo.settings` para los comandos administrativos y para WSGI.

La imagen de ejecución conserva Ubuntu 16.04.7, Python 3.5.2, Django 2.2.2, SQLite 3.11.0, Apache 2.4.18 y mod_wsgi 4.3.0. El archivo `requirements-legacy.txt` fija las seis versiones observadas en el virtualenv y el SHA-256 de cada wheel. Una etapa de construcción usa Python 3.12 para descargar los wheels por TLS. Solo el árbol de ejecución con Python 3.5.2 llega a la imagen final, donde la instalación se hace desde los wheels verificados. Los paquetes principales de Ubuntu se fijan a versiones disponibles en los repositorios Xenial. La disponibilidad futura de esos repositorios y de los registros de imágenes sigue siendo necesaria para reconstruir.

El intérprete del virtualenv informa una compilación de noviembre de 2018. El paquete Xenial de la imagen informa enero de 2021. Ambos son Python 3.5.2. Para cargar la aplicación con mod_wsgi 4.3.0 en Docker, `PYTHONPATH` incluye explícitamente el árbol de la aplicación y el directorio de dependencias. `DEBUG` está desactivado en la copia dockerizada.

Se retiraron del árbol de trabajo el SQLite y los bytecodes que estaban versionados. El SQLite previo del fork se guardó como `fork-db.sqlite3` en la carpeta privada local. El historial Git todavía contiene copias y claves anteriores. La etapa local usa la clave exacta del origen mediante un archivo privado para preservar la verificación de datos firmados. La misma clave ya aparece en Git. Antes de abrir el destino al público, corresponde acordar la rotación, que invalida firmas y sesiones anteriores. Los hashes de contraseñas de Django se conservan con la base.

## Iniciar y detener en Windows

Desde el checkout, con Docker Desktop en modo Linux y el comando `docker compose`. El resguardo obtenido el 15 de diciembre a las 02:26 UTC quedó en `%LOCALAPPDATA%\DatosLab\CineInfo\backups\20261215T022620Z`. El secreto está en `%LOCALAPPDATA%\DatosLab\CineInfo\django-secret-key`, y el `.env` local ignorado apunta a ese archivo. En otra máquina, copie `.env.example` a `.env` y ajuste la ruta absoluta al secreto transferido por un canal privado. En Linux, el archivo fuente del secreto debe poder leerse desde el contenedor por UID o GID 33 (`www-data`). Controle también los permisos de su directorio en el host.

```powershell
Set-Location 'C:\Users\lagos\OneDrive\Proyectos\datoslab-docker\CineInfo'
docker compose build
$backup = Join-Path $env:LOCALAPPDATA 'DatosLab\CineInfo\backups\20261215T022620Z\db.sqlite3'
Get-FileHash -Algorithm SHA256 -LiteralPath $backup

# Ejecutar esta importación una vez, para un volumen vacío.
docker compose run --rm --no-deps -T --user 33:33 -v "${backup}:/import/db.sqlite3:ro" web python3.5 /app/ops/db_state.py --seed /import/db.sqlite3
docker compose up -d --wait
docker compose ps

# Para apagar y volver a utilizar los volúmenes posteriormente.
docker compose down
```

La interfaz disponible es [http://127.0.0.1:8080/admin/](http://127.0.0.1:8080/admin/). Compose publica en loopback y mantiene SQLite y sus archivos auxiliares juntos en el volumen `sqlite`. El volumen `media` reserva un directorio escribible para subidas. El URLconf actual carece de una ruta pública de medios. El importador valida la base y crea la copia de trabajo de forma atómica. Rechaza sustituir una base existente. Apache se niega a iniciar antes de la primera importación. Para reiniciar use `docker compose up -d --wait`. Mantenga los volúmenes al detener Compose.

Para comparar una copia restaurada, ejecute `python ops/db_state.py $backup` en el host y `docker compose exec -T --user 33:33 web python3.5 /app/ops/db_state.py /srv/cineinfo/data/db.sqlite3` sobre el volumen. Ambos emiten el esquema, los recuentos y el resultado de las comprobaciones de integridad y claves foráneas.

## Repetir el respaldo en origen

El archivo original recuperado tiene 40 960 bytes y SHA-256 `9a33340521d22593847ccf679359ef7d89777611c2dd3fd98c52c7f4a384d88e`. Se guardó como solo lectura fuera de OneDrive y fuera del repositorio, junto con su hash y una copia privada de la configuración Apache. El volumen se inicializa a partir de una copia de esos bytes. La copia inicial salió de `/dev/vda1`, un filesystem ext4 local.

`ops/snapshot_sqlite.py` se envía por stdin y se ejecuta con `python3 -B -` en el servidor. Abre el archivo en modo lectura y toma el bloqueo POSIX compartido del VFS Unix de SQLite. Mientras lee, un escritor de SQLite necesita un bloqueo exclusivo para modificar el archivo principal. El programa verifica la cabecera en modo rollback y rechaza cualquier journal, WAL o SHM presente. Liberado el bloqueo, envía los bytes desde memoria y emite SHA-256 por stderr. Solo se usan lecturas de archivos en origen. Si el bloqueo está ocupado o aparece un journal transitorio, repita la lectura. Si persiste un journal, cambia el filesystem o aparece WAL, detenga el procedimiento y acuerde con el responsable otro mecanismo de snapshot o una pausa autorizada de escrituras. [Bloqueos SQLite](https://www.sqlite.org/lockingv3.html) · [Formato del archivo](https://www.sqlite.org/fileformat.html)

Ejemplo desde Git Bash en Windows, situándose en el checkout. Use una carpeta privada, no sincronizada y con permisos restringidos. El host SSH debe tener su clave verificada en `known_hosts`.

```bash
backup="/ruta/privada/cineinfo/$(date -u +%Y%m%dT%H%M%SZ)"
umask 077
mkdir -p "$(dirname "$backup")" && mkdir "$backup"
ssh -T -o StrictHostKeyChecking=yes root@ssh.datoslab.cl \
  'findmnt -n -o FSTYPE -T /home/cineinfo/cineinfo/public_html/db.sqlite3'
# Continuar si la salida confirma ext4 local.
ssh -T -o StrictHostKeyChecking=yes root@ssh.datoslab.cl \
  'python3 -B - /home/cineinfo/cineinfo/public_html/db.sqlite3' \
  < ops/snapshot_sqlite.py > "$backup/db.sqlite3.partial"
# Continuar si SSH termina con código 0 y este hash coincide con el impreso por SSH.
sha256sum "$backup/db.sqlite3.partial"
python ops/db_state.py "$backup/db.sqlite3.partial"
# Solo después de que las verificaciones anteriores pasen.
mv "$backup/db.sqlite3.partial" "$backup/db.sqlite3"
chmod a-w "$backup/db.sqlite3"
```

## Corte definitivo y reversión

1. Cuando se defina el destino, preparar un host Linux amd64 con Docker, almacenamiento local para SQLite, un respaldo privado independiente y un proxy HTTPS para el dominio. Construir o transferir la imagen, registrar su digest y restaurar en volúmenes de ensayo. En Linux, usar el mismo comando de importación con una ruta absoluta al respaldo y `-v "${backup}:/import/db.sqlite3:ro"`.
2. Configurar `CINEINFO_ALLOWED_HOSTS=cineinfo.datoslab.cl`. Si el proxy termina TLS, habilitar `CINEINFO_BEHIND_HTTPS_PROXY=1` y configurar el proxy para preservar `Host` y sobrescribir `X-Forwarded-Proto` con el esquema real. Probar el dominio con resolución local o `curl --resolve` y un certificado válido antes del cambio público. Documentar previamente los registros A/AAAA, TTL y la ventana de corte.
3. Con autorización concreta, poner únicamente CineInfo en mantenimiento en origen, drenar solicitudes y verificar que ya no recibe escrituras. Volver a comprobar el código, archivo de clave, estáticos y posibles subidas. Obtener una nueva copia consistente y comparar hash, esquema e integridad. Restaurarla en un volumen de destino vacío. Mantener origen fuera de escritura y restringir escrituras en destino durante las pruebas previas al cambio.
4. Cambiar los registros autorizados al destino, comprobar DNS y certificado desde fuera y validar raíz, estáticos, administración y acceso a los datos por HTTPS. Habilitar escrituras solo en destino. Conservar el respaldo final y el origen durante la ventana acordada de reversión y verificar las demás aplicaciones antes de retirar el servidor.
5. Si se revierte antes de aceptar escrituras nuevas, devolver DNS al valor registrado, mantener bloqueadas las escrituras del destino y reactivar el origen con autorización. Si el destino ya recibió escrituras, inmovilizar ambos servicios, resguardar sus bases y acordar cómo incorporar los cambios al origen antes de reactivarlo. Verificar integridad, administración, DNS y TLS después de la reversión.

## Pruebas locales

- Docker construyó la imagen, Apache pasó `configtest`, `pip check` confirmó las dependencias y `manage.py check` terminó sin incidencias. El servicio quedó saludable en loopback.
- `integrity_check` y `foreign_key_check` pasaron tanto en el respaldo como en el volumen restaurado. El respaldo y la base restaurada coincidieron byte a byte, con el mismo esquema y los mismos recuentos.
- `/` devolvió 404, `/admin/` redirigió al inicio de sesión y `/admin/login/` devolvió 200. Los 119 estáticos de la imagen coincidieron por SHA-256 con el checkout y se comprobó por HTTP la entrega de CSS, JavaScript y SVG del administrador. Los estáticos inexistentes devolvieron 404 y un host no permitido devolvió 400.
- En un volumen de prueba independiente, un administrador temporal inició sesión por HTTP, leyó el listado de usuarios y creó un grupo desde el administrador. El grupo, la sesión y la auditoría persistieron después de recrear el contenedor. Se eliminó ese volumen de prueba y se volvió a comparar la base principal con el respaldo. La contraseña de la cuenta existente queda sin validar.

| Tabla | Filas en el respaldo y en el volumen inicial |
| --- | ---: |
| `auth_group` | 0 |
| `auth_group_permissions` | 0 |
| `auth_permission` | 24 |
| `auth_user` | 1 |
| `auth_user_groups` | 0 |
| `auth_user_user_permissions` | 0 |
| `django_admin_log` | 0 |
| `django_content_type` | 6 |
| `django_migrations` | 17 |
| `django_session` | 0 |
| `sqlite_sequence` | 6 |

Quedan pendientes la selección del destino, el ensayo con TLS, la copia final, el cambio DNS y la validación posterior al corte. La inspección y el rescate de archivos se hicieron con acceso operativo de solo lectura.
