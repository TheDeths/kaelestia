# Instalación y reparación

## Elegir una versión

En el equipo de destino necesitas CachyOS, Python 3.9 o posterior y una base compatible de Caelestia, Quickshell y Hyprland. Para descargar un repositorio privado, inicia sesión con `gh auth login`.

~~~fish
gh repo clone TheDeths/kaelestia kaelestia-restauracion
and cd kaelestia-restauracion
git tag --list --sort=-version:refname
~~~

En una copia de trabajo nueva, puedes usar `git switch --detach ETIQUETA` con una etiqueta de la lista. Comprueba que la versión elegida contiene `kaelestia.json`. Una release que distribuya solo la herramienta sirve para hacer la captura inicial.

## Dependencias

Si existe `paquetes/repositorios.txt`, revisa la lista antes de ejecutar `python3 kaelestia.py paquetes`. El comando llama a `sudo pacman -S --needed` con esos nombres y usa los repositorios habilitados en el equipo de destino. En `paquetes/externos.txt` figuran los paquetes explícitos de origen externo. Comprueba su procedencia e instálalos aparte si los necesitas. Las listas contienen nombres de paquetes y no fijan sus versiones.

Si Caelestia instala su árbol base en `/etc/xdg/quickshell/caelestia`, puedes copiarlo primero a un perfil nuevo para tener sus recursos originales. Ejecuta este bloque en el equipo de destino.

~~~fish
if test -d /etc/xdg/quickshell/caelestia; and not test -e "$HOME/.config/quickshell/caelestia"; and not test -L "$HOME/.config/quickshell/caelestia"
    mkdir -p "$HOME/.config/quickshell"
    and cp -a -- /etc/xdg/quickshell/caelestia "$HOME/.config/quickshell/caelestia"
end
~~~

## Fish de Caelestia

En algunos equipos, `~/.config/fish` apunta a `~/.local/share/caelestia/fish`. La captura guarda los archivos `.fish`, los temas `.theme` y la lista `fish_plugins` de ese perfil bajo `home/.local/share/caelestia/fish/`. El historial, las variables universales, los archivos filtrados por posibles credenciales y los enlaces internos quedan fuera. Los motivos de omisión aparecen en el informe privado.

Para añadir Fish a una captura existente, usa la versión actual del kit. Sustituye `$captura` por la ruta de tu copia si la variable ya no existe en tu terminal.

~~~fish
set kit (mktemp -d)
and gh repo clone TheDeths/kaelestia "$kit"
and python3 "$kit/kaelestia.py" completar-fish --repo "$captura"
~~~

Al ejecutar `./instalar.sh --solo fish`, el instalador reutiliza el enlace de Caelestia. Si la ruta de configuración está libre, copia los archivos al perfil y crea un enlace relativo para ese usuario. Si en el equipo de destino ya hay un directorio de Fish normal, aplica allí los ajustes. Un enlace hacia otra ubicación requiere revisión. `./recuperar.sh` conserva un enlace preexistente y retira el que creó esa instalación.

## Modo Eco

Si el modo Eco está instalado, el componente `caelestia` también recoge el script ejecutable `~/.local/bin/eco-mode`. Una reparación con `--solo caelestia` restaura el servicio QML y el ejecutable. Las herramientas de energía, brillo y monitor que use tu equipo deben estar instaladas.

Para completar una captura anterior, ejecuta la versión actual de la herramienta desde otra carpeta. Indica la ruta de tu captura. Se conservan los ajustes ya guardados y se añaden los archivos de Eco que falten. El comando también actualiza la herramienta y las guías reconocidas de esa captura. Revisa los cambios preparados antes de publicarlos.

~~~fish
set kit (mktemp -d)
and gh repo clone TheDeths/kaelestia "$kit"
and python3 "$kit/kaelestia.py" completar-eco --repo "$captura"
~~~

## Scripts de GameMode, fondos y atajos

La captura busca siete scripts concretos en `~/.local/bin/`. El componente `caelestia` guarda `gamemode-profile` y `caelestia-video-thumb`. El componente `hyprland` guarda `hypr-dpms`, `panic-soft`, `toggle_focus.sh`, `noctalia/screenshot` y `noctalia/color-picker`. El manifiesto registra sus permisos de origen. Los scripts se restauran con el componente que los usa.

Para añadirlos a una captura anterior, usa la herramienta actual y la ruta de la captura en `$captura`.

~~~fish
set kit (mktemp -d)
and gh repo clone TheDeths/kaelestia "$kit"
and python3 "$kit/kaelestia.py" completar-scripts --repo "$captura"
and git -C "$captura" diff --cached -- home/.local/bin
~~~

El comando muestra cuántos de los siete scripts están en la captura. Si omite alguno, indica la ruta y el motivo. Puedes repetirlo después de revisar la omisión. El atajo que llama a `noctalia/center-window` requiere que ese script esté presente en el equipo. Fish admite un archivo opcional `~/.config/caelestia/user-config.fish`.

## Aplicar ajustes

~~~fish
./instalar.sh --ver
./instalar.sh
~~~

Para reparar solo una parte, usa `./instalar.sh --solo hyprland` o cambia el nombre por `caelestia`, `fish`, `terminal`, `escritorio`, `audio` o `servicios`. El manifiesto indica cuáles están presentes. El instalador adapta las rutas que contienen `@@KAELESTIA_HOME@@/` al usuario de destino. Los GIF, MP4, fotos, tipografías y demás archivos binarios deben estar disponibles por separado si tus ajustes los referencian.

Para los archivos administrativos capturados, revisa su compatibilidad con el hardware antes de aplicarlos.

~~~fish
sudo ./instalar.sh --sistema --ver
sudo ./instalar.sh --sistema
~~~

Los servicios y las reglas se activan por separado. Para recargar Caelestia después de reparar su panel, ejecuta `caelestia shell -k` y después `caelestia shell -d`.
