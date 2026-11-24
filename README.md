# Kaelestia

Dotfiles de TheDeths para CachyOS. Kaelestia reúne los ajustes del escritorio basado en Caelestia, Hyprland y Fish para poder reparar un componente, recordar qué cambió entre versiones y volver a la instalación anterior.

## Empezar

En el equipo de origen necesita Python 3.9 o posterior y Git 2.28 o posterior. Para publicar en GitHub también necesita `gh` autenticado con la cuenta TheDeths. En CachyOS puedes instalar las herramientas con `sudo pacman -S --needed python git github-cli`.

Guarda `kaelestia.py` en `~/Downloads`. Ejecuta el inventario cuando quieras. Haz la captura cuando hayas probado los cambios de tu escritorio.

~~~fish
python3 "$HOME/Downloads/kaelestia.py" inventario
python3 "$HOME/Downloads/kaelestia.py" preparar --paquetes --sistema
and cd "$HOME/kaelestia"
and git diff --cached --stat
~~~

La captura crea una carpeta nueva. Si `~/kaelestia` ya existe, puedes elegir otra con `preparar --repo "$HOME/kaelestia-captura"`. Para incorporar la documentación a una captura hecha con el script anterior, usa `python3 "$HOME/Downloads/kaelestia.py" documentar --repo "$HOME/kaelestia"` y revisa los cambios en Git.

## Qué hay en el repositorio

| Ruta | Contenido |
| --- | --- |
| `home/` | Ajustes de usuario detectados. Conservan su ruta relativa al directorio personal. |
| `sistema/` | Selección opcional de ajustes administrativos y servicios conocidos. |
| `paquetes/` | Listas opcionales de paquetes explícitos de pacman, separadas por disponibilidad en los repositorios. |
| `kaelestia.json` | Manifiesto de archivos capturados, componentes y permisos. |
| `instalar.sh` y `recuperar.sh` | Aplicación de ajustes por componente y restauración de la última instalación. |
| `kaelestia.py` | Captura, documentación, publicación y creación de versiones. |

Las carpetas de configuración y el manifiesto aparecen al capturar el equipo. Una distribución inicial de la herramienta puede contener únicamente el código y las guías.

## Una reparación frecuente

Desde la raíz de una **captura**, estos comandos muestran los cambios y restauran la versión guardada del panel de Caelestia. Cada instalación que cambia archivos deja su propio respaldo.

~~~fish
./instalar.sh --solo caelestia --ver
./instalar.sh --solo caelestia
~~~

Para volver al estado inmediatamente anterior a esa instalación, usa `./recuperar.sh`. Para instalar desde una versión del repositorio, consulta la guía de instalación.

## Guías

- [Instalar en CachyOS y reparar componentes](docs/INSTALACION.md)
- [Recuperar los ajustes desde el escritorio o una TTY](docs/RECUPERACION.md)
- [Revisar la captura y publicar en GitHub](docs/PUBLICACION.md)
- [Crear y descargar releases](docs/VERSIONES.md)
- [Historial de cambios](CHANGELOG.md)

## Procedencia

Kaelestia es una configuración personal basada en Caelestia. Conserva las licencias y los avisos originales junto a los archivos derivados. Los recursos multimedia que el usuario proporciona en su equipo quedan fuera de la captura.
