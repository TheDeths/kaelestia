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
