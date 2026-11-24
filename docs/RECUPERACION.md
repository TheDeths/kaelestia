# Recuperar la configuración

**Si se dañó un componente**, ejecuta `./instalar.sh --solo COMPONENTE --ver` desde una captura que funcionaba. Después quita `--ver` para aplicar la versión guardada.

**Si el problema apareció al instalar los dotfiles**, recupera el estado que había en ese equipo justo antes de aplicar el cambio.

~~~fish
./recuperar.sh --ver
./recuperar.sh
~~~

Si la sesión gráfica falla, abre una TTY con Ctrl+Alt+F3, inicia sesión, entra en la carpeta de tu captura y ejecuta los mismos comandos. La recuperación funciona localmente y puedes usarla sin conexión.

## Cómo funciona

Cada instalación que modifica archivos crea un registro y copias de los archivos previos. Ante un fallo de escritura, el instalador intenta deshacer los cambios iniciados. Tras un corte inesperado, puedes ejecutar el recuperador. Restaura los archivos anteriores y retira los que creó esa instalación. Si encuentra una edición posterior, conserva una copia en `posteriores/` antes de restaurar.

La primera ejecución recupera la instalación pendiente más reciente. Repite `--ver` antes de retroceder otro paso. El estado de usuario se guarda en `~/.local/state/kaelestia/respaldos/`. Los cambios administrativos tienen un historial separado en `/var/backups/kaelestia/respaldos/` y se recuperan con `sudo ./recuperar.sh --sistema`.

El historial local conserva las copias previas de ese equipo. Git y las releases guardan las versiones que decidiste publicar. Pacman gestiona los paquetes instalados. Si se pierde el disco, podrás recuperar desde GitHub los ajustes incluidos en una captura publicada.
