#!/usr/bin/env python3
"""Dotfiles de CachyOS. Requiere Linux, Python 3.9+ y Git 2.28+ para preparar."""
import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid

HOME = Path.home().resolve()
SOURCE = Path(__file__).resolve()
DEFAULT_REPO = SOURCE.parent if (SOURCE.parent / "kaelestia.json").is_file() else HOME / "kaelestia"
LOCAL = HOME / ".local/state/kaelestia"
SYSTEM_STATE = Path("/var/backups/kaelestia")
ECO_HELPER = ".local/bin/eco-mode"
ECO_SERVICE = ".config/quickshell/caelestia/services/Eco.qml"
SCRIPTS = {
    "caelestia": (".local/bin/gamemode-profile", ".local/bin/caelestia-video-thumb"),
    "hyprland": (".local/bin/hypr-dpms", ".local/bin/panic-soft", ".local/bin/toggle_focus.sh",
                 ".local/bin/noctalia/screenshot", ".local/bin/noctalia/color-picker"),
}
SCRIPT_PATHS = {ECO_HELPER}.union(*SCRIPTS.values())
FISH_CONFIG = ".config/fish"
FISH_DATA = ".local/share/caelestia/fish"
FISH_REL_LINK = os.path.relpath(FISH_DATA, Path(FISH_CONFIG).parent)
GROUPS = {
    "caelestia": (".config/quickshell/caelestia", ".config/caelestia", ECO_HELPER, *SCRIPTS["caelestia"]),
    "hyprland": (".config/hypr", *SCRIPTS["hyprland"]),
    "fish": (FISH_CONFIG,),
    "terminal": (".config/kitty", ".config/alacritty", ".config/foot", ".config/ghostty/config",
                 ".config/starship.toml", ".config/fastfetch/config.jsonc"),
    "escritorio": (".config/waybar", ".config/rofi", ".config/fuzzel", ".config/mako",
                   ".config/kanshi", ".config/wlogout", ".config/uwsm/default-id",
                   ".config/gtk-3.0/settings.ini", ".config/gtk-4.0/settings.ini",
                   ".config/qt5ct/qt5ct.conf", ".config/qt6ct/qt6ct.conf",
                   ".config/fontconfig", ".config/Kvantum/kvantum.kvconfig",
                   ".config/dunst/dunstrc", ".config/btop/btop.conf"),
    "audio": (".config/pipewire", ".config/wireplumber"),
    "servicios": (".config/systemd/user",),
    "sistema": ("etc/sysctl.d", "etc/modprobe.d", "etc/modules-load.d", "etc/udev/rules.d",
                "etc/keyd", "etc/systemd/journald.conf.d", "etc/systemd/sleep.conf.d",
                "etc/systemd/logind.conf.d", "etc/gpu-guard.conf",
                "etc/systemd/system/gpu-guard.service", "etc/systemd/system/gpu-guard-boot.service",
                "usr/local/bin/gpu-guard"),
}
EXT = set("qml js mjs json jsonc conf cfg ini fish sh bash py lua toml yaml yml css rasi xml rules kvconfig service timer socket path target frag vert glsl layout colorscheme qmltypes qmlproject".split())
SPECIAL = {"qmldir", "config", "default-id", "dunstrc", "gpu-guard"}
BLOCK_PATH = re.compile(r"(?:^|[._-])(?:backup[s]?|respaldo[s]?|bak|old|orig|save|swp|cache|state|history|recent|logs?|cookies?|credentials?|secrets?|tokens?|passwords?|private|keyrings?|sessions|autologin|netrc|env|fish_variables|bookmarks?|accounts?|addresses)(?:$|[._-])", re.I)
BLOCK_DIR = {".git", "node_modules", "__pycache__", "downloads", "pictures", "wallpapers", "documents", "userdata", "personal", "backups", "build"}
SECRET = re.compile(
    r"-----BEGIN [^-\n]*PRIVATE KEY-----|\b(?:github_pat_|gh[pousr]_|glpat-|sk-(?:proj-)?|xox[baprs]-)[A-Za-z0-9_-]{12,}|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|://[^/\s:@]+:[^/\s@]+@|\bBearer\s+[A-Za-z0-9_.+/=-]{12,}|"
    r'''(?im:^[^\n#]{0,100}?\b(?:[\w-]*(?:api[_-]?key|password|passwd|access[_-]?key|auth[_-]?token|secret|token))["']?\s*(?:=|:|\s)\s*["']?(?![\s"'$\{])[^\s"',;#}]{4,})'''
)
INLINE_SECRET = re.compile(
    r"""(?ix)["'](?:[a-z0-9_-]*(?:api[_-]?key|passw(?:or)?d|auth[_-]?token|access[_-]?token|refresh[_-]?token|secret|token))["']\s*:\s*["'](?![$\{])[^"'\n]{4,}["']"""
)
HOME_MARK = "@@KAELESTIA_HOME@@"
LIMIT = 2 * 1024 * 1024

def fail(message):
    raise ValueError(message)

def kind(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return "missing"
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISDIR(mode):
        return "dir"
    return "link" if stat.S_ISLNK(mode) else "special"

def clean_parts(base, path):
    rel = path.relative_to(base)
    if ".." in rel.parts or any(ord(c) < 32 for c in str(rel)):
        fail(f"Ruta no válida: {rel!r}")
    p = base
    for part in rel.parts[:-1]:
        p = p / part
        if kind(p) not in {"dir", "missing"}:
            fail(f"Directorio especial o enlace: {p}")

def excluded(name):
    return (name.startswith(".") or name.endswith(("~", ".pacnew", ".pacsave")) or
            name.lower() in BLOCK_DIR or BLOCK_PATH.search(name) is not None or
            any(ord(c) < 32 for c in name))

def atomic(path, data, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".kaelestia-")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            os.fchmod(out.fileno(), mode)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
        folder = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)
    finally:
        Path(tmp).unlink(missing_ok=True)

def save_json(path, value):
    atomic(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def key_for(group, rel):
    return ("sistema/" if group == "sistema" else "home/") + rel

def os_root(group):
    return Path("/") if group == "sistema" else HOME

def is_caelestia_fish_link(base):
    path = base / FISH_CONFIG
    return kind(path) == "link" and os.readlink(path) in {str(base / FISH_DATA), FISH_REL_LINK}

def checked_rel(group, rel):
    p = Path(rel)
    roots = (FISH_CONFIG, FISH_DATA) if group == "fish" else GROUPS.get(group, ())
    if (group not in GROUPS or (group == "fish" and rel in roots) or p.is_absolute() or ".." in p.parts or p.as_posix() != rel or
            any(ord(c) < 32 for c in rel) or
            not any(rel == root or (root not in SCRIPT_PATHS and rel.startswith(root + "/")) for root in roots)):
        fail(f"Ruta fuera de la selección: {rel!r}")
    return p

def scan(group, start, skipped):
    base = os_root(group)
    def omit(p, why):
        skipped.append((why, key_for(group, str(p.relative_to(base)))))
    start_path = base / start
    try:
        clean_parts(base, start_path)
        if group == "fish" and start == FISH_CONFIG and is_caelestia_fish_link(base):
            start_path = base / FISH_DATA
            clean_parts(base, start_path)
            if kind(start_path) != "dir":
                omit(start_path, "destino Fish ausente o no es un directorio regular")
                return
    except ValueError:
        omit(start_path, "directorio enlazado")
        return
    def visit(p):
        try:
            t = kind(p)
            rel = str(p.relative_to(base))
            if t == "link":
                omit(p, "enlace simbólico")
            elif excluded(p.name):
                omit(p, "nombre excluido")
            elif t == "dir":
                if rel in SCRIPT_PATHS:
                    omit(p, "se esperaba un archivo ejecutable")
                    return
                for child in sorted(p.iterdir()):
                    yield from visit(child)
            elif t == "file":
                fish_format = group == "fish" and (p.suffix.lower() in {".fish", ".theme"} or p == start_path / "fish_plugins")
                if group == "fish" and start_path == base / FISH_DATA and not fish_format:
                    omit(p, "formato fuera de la selección de Fish")
                    return
                license_file = group == "caelestia" and p.name.split(".")[0].upper() in {"LICENSE", "LICENCE", "COPYING", "NOTICE"}
                if not (rel in SCRIPT_PATHS or license_file or fish_format) and p.suffix.lower().lstrip(".") not in EXT and p.name not in SPECIAL:
                    omit(p, "formato fuera de selección")
                    return
                if p.stat().st_nlink != 1:
                    omit(p, "enlace físico")
                    return
                if p.stat().st_size > LIMIT:
                    omit(p, "más de 2 MiB")
                    return
                with p.open("rb") as f:
                    data = f.read(LIMIT + 1)
                if len(data) > LIMIT or b"\x00" in data:
                    omit(p, "binario o muy grande")
                    return
                txt = data.decode("utf-8")
                if SECRET.search(txt) or INLINE_SECRET.search(txt) or HOME_MARK in txt:
                    omit(p, "revisar posibles credenciales o marcador reservado")
                    return
                if group != "sistema":
                    txt = txt.replace(str(HOME) + "/", HOME_MARK + "/")
                mode = stat.S_IMODE(p.stat().st_mode) & 0o777
                if rel == ECO_HELPER and (not data.startswith(b"#!") or not mode & stat.S_IXUSR):
                    omit(p, "eco-mode debe ser un script ejecutable por el usuario")
                    return
                yield rel, txt.encode(), mode
            elif t != "missing":
                omit(p, "archivo especial")
        except (OSError, UnicodeError) as err:
            omit(p, type(err).__name__)
    yield from visit(start_path)

def inventory():
    info = Path("/etc/os-release")
    distro = next((line.split("=", 1)[1].strip('"') for line in info.read_text().splitlines()
                   if line.startswith("PRETTY_NAME=")), "Linux") if info.exists() else "Linux"
    print(distro)
    for group, roots in GROUPS.items():
        present = [r for r in roots if os.path.lexists(os_root(group) / r)]
        if present:
            print(group + ": " + ", ".join(present))
    cfg = HOME / ".config"
    known = {root.split("/")[1] for roots in GROUPS.values() for root in roots if root.startswith(".config/")}
    if cfg.is_dir():
        other = sorted(p.name for p in cfg.iterdir() if p.name not in known and not p.name.startswith(".") and p.is_dir())
        if other:
            print("Otros directorios de configuración (solo nombres, fuera de la selección): " + ", ".join(other))

def package_list(query):
    if not shutil.which("pacman"):
        fail("No se encuentra pacman. Quita --paquetes para capturar solo ajustes.")
    env = dict(os.environ, LC_ALL="C")
    p = subprocess.run(["pacman", query], capture_output=True, text=True, env=env)
    if p.returncode != 0 and not (p.returncode == 1 and not p.stdout.strip() and not p.stderr.strip()):
        fail("pacman no pudo leer la base de paquetes: " + p.stderr.strip())
    names = sorted(set(p.stdout.splitlines()))
    if not all(re.fullmatch(r"[a-zA-Z0-9@_+][a-zA-Z0-9@_.+-]*", n) for n in names):
        fail("Nombre de paquete inesperado.")
    return names

DOCUMENTS = {
    "README.md": """# Kaelestia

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
""",
    "CHANGELOG.md": """# Historial de cambios

## Pendiente

- La captura incluye siete scripts de Caelestia e Hyprland con sus permisos. `completar-scripts` los incorpora también a una captura anterior.

- Fish reconoce el perfil enlazado de Caelestia, lo incorpora a capturas anteriores con `completar-fish` y restablece el enlace en equipos nuevos.

- El componente Caelestia incluye el ejecutable de Eco y permite incorporarlo a una captura anterior con `completar-eco`.

## v0.1.0

- Captura por componentes de los ajustes de CachyOS, con selección opcional de paquetes y archivos administrativos.
- Instalación de un componente o del conjunto de ajustes de usuario, con vista previa y respaldos antes de escribir.
- Recuperación de la instalación anterior y conservación de ediciones posteriores.
- Publicación privada en GitHub y distribución de la herramienta con notas de versión y una suma SHA-256.
""",
    "docs/INSTALACION.md": """# Instalación y reparación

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
""",
    "docs/RECUPERACION.md": """# Recuperar la configuración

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
""",
    "docs/PUBLICACION.md": """# Revisar y publicar

## Revisar qué se va a subir

~~~fish
git diff --cached --stat
git diff --cached -- home sistema paquetes
~~~

Se recorren únicamente las rutas de configuración seleccionadas en `kaelestia.py`. El perfil Fish admite el enlace de Caelestia descrito en la guía de instalación. Se excluyen los demás enlaces simbólicos, los archivos con varios enlaces físicos, los formatos binarios, los historiales y los nombres sensibles. El filtro de credenciales reconoce algunos patrones. Revisa también los valores de texto y las rutas a archivos personales que puedan aparecer en tus ajustes. Las listas opcionales de paquetes revelan los nombres de las aplicaciones instaladas.

Si hubo omisiones, el script imprime la ruta del informe privado en `~/.local/state/kaelestia/`. Para excluir un archivo concreto en una nueva captura, añade, por ejemplo, `--omitir 'home/.config/hypr/local.conf'`. Usa `--repo` para elegir una carpeta nueva cuando ya exista una captura.

## Primera publicación

Verifica que la cuenta activa sea TheDeths. La captura inicial se publica en `TheDeths/kaelestia` como repositorio privado.

~~~fish
gh auth status
gh api user --jq .login
python3 kaelestia.py publicar
~~~

Si el repositorio existe y está vacío, se usa directamente. Si contiene la plantilla de Kaelestia, la publicación conserva su historial. Una rama remota con contenido diferente se protege contra sobrescritura. El primer commit de la captura usa el correo privado de GitHub de la cuenta. El script valida el destino y los archivos preparados.

## Actualizar los dotfiles

Haz una nueva captura en otra carpeta con las mismas opciones. Compara `home/`, `sistema/`, `paquetes/` y `kaelestia.json`. Copia al repositorio original los cambios deseados y sus entradas del manifiesto. Anota el efecto para el usuario en `CHANGELOG.md`, bajo «Pendiente». Añade únicamente los archivos revisados con `git add -- RUTAS`. Comprueba `git diff --cached`, crea el commit y ejecuta `git push origin main`.
""",
    "docs/VERSIONES.md": """# Publicar una release

La etiqueta usa el formato `vMAYOR.MENOR.PARCHE`. Elige un cambio de parche para una corrección, uno menor para una función compatible y uno mayor para un cambio incompatible. GitHub vincula cada release al commit etiquetado. La fecha de publicación se ve en Releases.

1. Mueve las entradas de «Pendiente» a una sección propia de `CHANGELOG.md`, por ejemplo `## v0.2.0`. Explica qué cambia para quien instala la configuración y cómo migrar si hace falta.
2. Revisa las diferencias, confirma los cambios en Git y sube el commit a `main`.
3. Desde la raíz del repositorio, ejecuta el comando con la etiqueta que acabas de documentar. Para la primera versión se usa el siguiente comando.

~~~fish
python3 kaelestia.py release v0.1.0
~~~

La herramienta comprueba que el commit local esté publicado en `main`, extrae las notas de su sección del changelog y publica `kaelestia.py` con `SHA256SUMS`. GitHub añade los archivos fuente del commit en ZIP y tar.gz. Un reintento comprueba la release existente. Si quedó un borrador de ese commit con las mismas notas, completa los adjuntos pendientes antes de publicarlo.

Para descargar la herramienta de una versión concreta usando tu cuenta de GitHub, elige una carpeta nueva.

~~~fish
mkdir -p "$HOME/Downloads/kaelestia-v0.1.0"
and cd "$HOME/Downloads/kaelestia-v0.1.0"
and gh release download v0.1.0 --repo TheDeths/kaelestia --pattern kaelestia.py --pattern SHA256SUMS
and sha256sum -c SHA256SUMS
~~~

El archivo `kaelestia.py` de cada release contiene la herramienta. Usa el ZIP de código fuente o clona la etiqueta para obtener los dotfiles si ese commit incluye una captura.
""",
}
WRAPPER = """#!/bin/sh
set -eu
dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$dir/kaelestia.py" ACTION --repo "$dir" "$@"
"""

def prepare(args):
    from fnmatch import fnmatchcase
    repo = args.repo.absolute()
    if repo.exists() or repo.is_symlink():
        fail(f"El destino ya existe. Elige una carpeta nueva con --repo: {repo}")
    if not repo.parent.is_dir():
        fail("Debe existir el directorio padre del repositorio.")
    if repo.resolve().is_relative_to(HOME / FISH_DATA):
        fail("El destino está dentro del perfil Fish de Caelestia.")
    for group, roots in GROUPS.items():
        for r in roots:
            if repo.resolve().is_relative_to(os_root(group) / r):
                fail("El destino está dentro de una carpeta que se capturaría.")
    repo.mkdir(mode=0o700)
    skipped = []
    files = []
    try:
        for group, roots in GROUPS.items():
            if group == "sistema" and not args.sistema:
                continue
            for root in roots:
                for rel, data, mode in scan(group, root, skipped):
                    key = key_for(group, rel)
                    logical = key_for(group, rel.replace(FISH_DATA + "/", FISH_CONFIG + "/", 1)) if group == "fish" else key
                    if any(fnmatchcase(key, pattern) or fnmatchcase(logical, pattern) for pattern in args.omitir):
                        skipped.append(("omitido a petición", key))
                        continue
                    atomic(repo / key, data, 0o755 if mode & 0o111 else 0o644)
                    files.append({"grupo": group, "ruta": rel, "modo": mode})
        if not files:
            fail("No se encontró ningún ajuste exportable. Ejecuta inventario para ver las rutas detectadas.")
        if args.paquetes:
            for name, query in [("repositorios", "-Qqen"), ("externos", "-Qqem")]:
                names = package_list(query)
                atomic(repo / "paquetes" / (name + ".txt"), "".join(n + "\n" for n in names).encode(), 0o644)
        save_json(repo / "kaelestia.json", {"formato": 1, "archivos": files})
        atomic(repo / "kaelestia.py", SOURCE.read_bytes(), 0o644)
        for action in ["instalar", "recuperar"]:
            atomic(repo / (action + ".sh"), WRAPPER.replace("ACTION", action).encode(), 0o755)
        for name, contents in DOCUMENTS.items():
            atomic(repo / name, contents.encode("utf-8"), 0o644)
        atomic(repo / ".gitignore", b"*~\n*.bak*\n.env*\n__pycache__/\n*.pyc\n*.log\n", 0o644)
        subprocess.run(["git", "-C", str(repo), "init", "-q", "-b", "main"], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "--", "."], check=True)
    except BaseException:
        # Solo retiramos la nueva carpeta que esta llamada creó.
        shutil.rmtree(repo)
        raise
    print(f"{len(files)} archivos de configuración preparados en {repo}.")
    print("Componentes:", ", ".join(f"{g} ({n})" for g, n in Counter(f["grupo"] for f in files).items()))
    report_omissions(skipped)
    if not any(e["ruta"].startswith(".config/quickshell/caelestia/") and e["ruta"].endswith(".qml") for e in files):
        print("Atención: la captura no contiene los módulos QML de Caelestia. Comprueba su ruta antes de publicar.")
    caelestia_paths = {e["ruta"] for e in files if e["grupo"] == "caelestia"}
    if ECO_SERVICE in caelestia_paths and ECO_HELPER not in caelestia_paths:
        print("Eco.qml está en la captura y falta ~/.local/bin/eco-mode. Revisa el origen y las omisiones.")
    print("Revisa los cambios con git diff --cached antes de publicar.")

def report_omissions(skipped):
    if skipped:
        folder = private_folder(LOCAL)
        report = folder / ("omisiones-" + stamp() + ".json")
        save_json(report, [{"motivo": why, "ruta": path} for why, path in skipped])
        print(f"{len(skipped)} omisiones. Informe privado: {report}")

def stamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "-" + uuid.uuid4().hex[:6]

def private_folder(folder):
    base = Path("/") if folder == SYSTEM_STATE else HOME
    clean_parts(base, folder)
    if kind(folder) not in {"dir", "missing"}:
        fail(f"Ruta de respaldo no válida: {folder}")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.stat().st_uid != os.geteuid() or stat.S_IMODE(folder.stat().st_mode) & 0o077:
        fail(f"El directorio debe ser privado (0700) y de tu propiedad: {folder}")
    return folder

@contextmanager
def locked(state):
    with (private_folder(state) / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield

def manifest(repo):
    if not (repo / "kaelestia.json").is_file():
        fail("Esta carpeta contiene la herramienta sin una captura. Ejecuta preparar en el equipo de origen o elige una versión con kaelestia.json.")
    obj = json.loads((repo / "kaelestia.json").read_bytes())
    if obj["formato"] != 1 or not isinstance(obj["archivos"], list):
        fail("Formato de manifiesto desconocido.")
    seen = set()
    for entry in obj["archivos"]:
        group, rel, mode = entry["grupo"], entry["ruta"], entry["modo"]
        checked_rel(group, rel)
        key = key_for(group, rel)
        if key in seen or not isinstance(mode, int) or not 0 <= mode <= 0o777:
            fail(f"Entrada inválida: {key}")
        seen.add(key)
    return obj["archivos"]

def fingerprint(data, mode):
    return [digest(data), mode]

def read_current(base, rel):
    p = base / rel
    clean_parts(base, p)
    t = kind(p)
    if t == "missing":
        return None, None
    if t != "file":
        fail(f"El destino es un enlace, directorio o archivo especial: {p}")
    s = p.stat()
    if base != Path("/") and s.st_uid != os.geteuid() and os.geteuid() != 0:
        fail(f"El archivo pertenece a otro usuario: {p}")
    if base != Path("/") and os.geteuid() != 0 and s.st_gid != os.getegid() and s.st_gid not in os.getgroups():
        fail(f"El grupo del archivo no se puede conservar: {p}")
    if s.st_nlink != 1:
        fail(f"El archivo tiene enlaces físicos: {p}")
    if s.st_mode & 0o7000 or os.listxattr(p):
        fail(f"El archivo tiene atributos especiales: {p}")
    return p.read_bytes(), stat.S_IMODE(s.st_mode)

def signature(data, mode):
    return None if data is None else fingerprint(data, mode)

def revisions(state):
    root = state / "respaldos"
    if not root.is_dir():
        return
    for folder in sorted(root.iterdir(), reverse=True):
        path = folder / "registro.json"
        if path.is_file():
            record = json.loads(path.read_bytes())
            if record["estado"] != "recuperado":
                yield folder, record

def restore(folder, rec, base, preview):
    log = folder / "registro.json"
    for entry in reversed(rec["archivos"][:rec["iniciados"]]):
        if entry.get("crear_enlace_fish"):
            link = base / FISH_CONFIG
            clean_parts(base, link)
            if kind(link) == "link" and os.readlink(link) == FISH_REL_LINK:
                identity = entry.get("identidad")
                current = link.lstat()
                if identity is None or identity == [current.st_dev, current.st_ino]:
                    print("Retirar enlace creado " + FISH_CONFIG)
                    if not preview:
                        link.unlink()
            continue
        rel = str(checked_rel(entry["grupo"], entry["ruta"]))
        dest = base / rel
        current, mode = read_current(base, rel)
        actual = signature(current, mode)
        if actual == entry["antes"]:
            continue
        original = None
        if entry["antes"] is not None:
            original = (folder / "antes" / rel).read_bytes()
            if digest(original) != entry["antes"][0]:
                fail(f"Respaldo dañado: {rel}")
        print(("Restaurar " if original is not None else "Retirar archivo creado ") + rel)
        if preview:
            continue
        if current is not None and actual != entry["despues"]:
            atomic(folder / "posteriores" / stamp() / rel, current, mode)
        if original is None:
            dest.unlink(missing_ok=True)
        else:
            atomic(dest, original, entry["antes"][1])
            owner = entry.get("propietario")
            if owner and (dest.stat().st_uid, dest.stat().st_gid) != tuple(owner):
                os.chown(dest, *owner)
    if not preview:
        rec["estado"] = "recuperado"
        save_json(log, rec)
        print(f"Recuperación terminada. Respaldo: {folder}")

def install(args, base, state):
    entries = [e for e in manifest(args.repo) if (e["grupo"] == "sistema") == args.sistema
               and (not args.solo or e["grupo"] == args.solo)]
    if not entries:
        fail("La captura no contiene archivos para esa selección.")
    fish_roots = {FISH_DATA if e["ruta"].startswith(FISH_DATA + "/") else FISH_CONFIG
                  for e in entries if e["grupo"] == "fish"}
    create_fish_link = False
    if fish_roots:
        if len(fish_roots) != 1:
            fail("El manifiesto mezcla dos ubicaciones de Fish.")
        fish_source = fish_roots.pop()
        clean_parts(base, base / FISH_CONFIG)
        config_kind = kind(base / FISH_CONFIG)
        linked = is_caelestia_fish_link(base)
        if config_kind not in {"missing", "dir"} and not linked:
            fail("Revisa el destino existente de ~/.config/fish antes de instalar Fish.")
        create_fish_link = config_kind == "missing" and fish_source == FISH_DATA
        fish_dest = FISH_DATA if linked or create_fish_link else FISH_CONFIG
    jobs = []
    for e in entries:
        rel = e["ruta"]
        src = args.repo / key_for(e["grupo"], rel)
        clean_parts(args.repo, src)
        if kind(src) != "file":
            fail(f"Falta el archivo regular: {src}")
        new = src.read_bytes()
        if not args.sistema:
            new = new.replace((HOME_MARK + "/").encode(), os.fsencode(str(HOME) + "/"))
        if e["grupo"] == "fish":
            rel = str(Path(fish_dest) / Path(rel).relative_to(fish_source))
        current, mode = read_current(base, rel)
        after_mode = e["modo"] if mode is None else e["modo"] & (mode | 0o700)
        before, after = signature(current, mode), fingerprint(new, after_mode)
        if before == after:
            continue
        s = (base / rel).stat() if current is not None else None
        owner = [s.st_uid, s.st_gid] if s else None
        jobs.append(({"grupo": e["grupo"], "ruta": rel, "antes": before, "despues": after,
                      "propietario": owner}, current, new))
        print(("Crear " if current is None else "Actualizar ") + rel)
    if create_fish_link:
        jobs.append(({"grupo": "fish", "ruta": FISH_CONFIG, "crear_enlace_fish": True}, None, None))
        print(f"Crear enlace {FISH_CONFIG} → {FISH_DATA}")
    if not jobs or args.ver:
        print(f"{len(jobs)} archivos con cambios.")
        return
    pending = next(revisions(state), None)
    if pending and pending[1]["estado"] == "instalando":
        fail("Hay una instalación interrumpida. Ejecuta recuperar.sh primero.")
    folder = state / "respaldos" / stamp()
    folder.mkdir(parents=True, mode=0o700)
    rec = {"estado": "instalando", "iniciados": 0, "archivos": [j[0] for j in jobs]}
    for entry, old, _ in jobs:
        if old is not None:
            atomic(folder / "antes" / entry["ruta"], old)
    log = folder / "registro.json"
    save_json(log, rec)
    try:
        for e, old, new in jobs:
            rel = e["ruta"]
            if e.get("crear_enlace_fish"):
                link = base / FISH_CONFIG
                clean_parts(base, link)
                link.parent.mkdir(parents=True, exist_ok=True)
                if kind(link) != "missing":
                    fail(f"El destino cambió durante la instalación: {link}")
                rec["iniciados"] += 1
                save_json(log, rec)
                try:
                    link.symlink_to(FISH_REL_LINK, target_is_directory=True)
                except OSError:
                    rec["iniciados"] -= 1
                    save_json(log, rec)
                    raise
                created = link.lstat()
                e["identidad"] = [created.st_dev, created.st_ino]
                continue
            if signature(*read_current(base, rel)) != e["antes"]:
                fail(f"El archivo cambió durante la instalación: {rel}")
            rec["iniciados"] += 1
            save_json(log, rec)
            atomic(base / rel, new, e["despues"][1])
            owner = e["propietario"]
            created = (base / rel).stat()
            if owner and (created.st_uid, created.st_gid) != tuple(owner):
                os.chown(base / rel, *owner)
        rec["estado"] = "instalado"
        save_json(log, rec)
    except BaseException:
        print(f"Instalación interrumpida. Restaurando desde {folder}", file=sys.stderr)
        restore(folder, rec, base, False)
        raise
    print(f"Instalación terminada. Respaldo: {folder}")

def install_packages(repo):
    filename = repo / "paquetes/repositorios.txt"
    if not filename.is_file():
        fail("Esta captura no contiene una lista de paquetes.")
    names = filename.read_text().splitlines()
    if not names:
        print("Lista de repositorios vacía.")
        return
    if not all(re.fullmatch(r"[a-zA-Z0-9@_+][a-zA-Z0-9@_.+-]*", n) for n in names):
        fail("La lista contiene un nombre de paquete inválido.")
    subprocess.run(["sudo", "pacman", "-S", "--needed", "--", *names], check=True)

def document(repo):
    repo = repo.resolve()
    manifest(repo)
    if git_text(repo, "rev-parse", "--show-toplevel") != str(repo):
        fail("Se necesita la raíz del repositorio de la captura.")
    updates = {}
    stage = []
    legacy = {
        "kaelestia.py": {"9e271e7568ed92c3b7f7abe4324d927fd08bd244bb5673de5592517ae391273f",
                         "e0a00263987df8169e9b9cc7817b81e60f9db49e8e6291aaaa7cc5572724728a",
                         "b611c6805e8ed89d4dcd37e949195df100d59a9a3e4629cdefae874391ef720d",
                         "c1b36ff2cb392befe03ec468e90f84b3083919b47025cf622179b6d251fb5148"},
        "docs/PUBLICACION.md": {"fcb2b77f7987e2c016ae87244c7c8d6f616acb8d507d63efac677c4a0af90043"},
        "README.md": {"57a1acfcf261db293c88b14b229e5d2520fa0d1440cecc86474188339de4b500"},
        "CHANGELOG.md": {"ab86e8ff5455ba88c07a323dc47ae9241554a716370debecc47058b1f6017332",
                         "deaad05d173cb8debece9630637f8014495bc92aa87b7fb67eaaf3643cebf67b",
                         "61cc6c9c3365db203abbc1fa53b0d831358abfa3fafcac57c481479c5ec42f0d"},
        "docs/INSTALACION.md": {"3a4df74f6a4baadae0f8b8db1aee824c5d210a026e88747187b183b9356b5e39",
                                "e003430bd11703408772c129168e4751938f14b290e0ce50d2e5b32421779c54",
                                "5722f6441e1348e508a8ad7743d7178d52f3fa6d94bda1517bcdde0e53751577"},
    }
    files = {name: contents.encode("utf-8") for name, contents in DOCUMENTS.items()}
    files["kaelestia.py"] = SOURCE.read_bytes()
    for name, data in files.items():
        path = repo / name
        clean_parts(repo, path)
        t = kind(path)
        if t == "file":
            old = path.read_bytes()
            if old == data:
                stage.append(name)
                continue
            if digest(old) not in legacy.get(name, ()):
                if name == "kaelestia.py":
                    fail("kaelestia.py contiene cambios locales. Compáralo con la nueva herramienta.")
                print("Se conserva tu documentación: " + name)
                continue
        elif t != "missing":
            fail("Ruta especial en el repositorio: " + name)
        stage.append(name)
        updates[name] = data
    for name, data in updates.items():
        atomic(repo / name, data, 0o644)
    if stage:
        git_run(repo, "add", "--", *stage)
    print("Guías y herramienta revisadas. Comprueba git diff --cached.")

def complete_component(repo, component):
    repo = repo.resolve()
    manifest_file = repo / "kaelestia.json"
    if kind(manifest_file) != "file":
        fail("Se necesita el manifiesto regular de una captura existente.")
    entries = manifest(repo)
    known = {(e["grupo"], e["ruta"]): e for e in entries}
    if component == "fish":
        skipped = []
        candidates = {("fish", rel): (data, mode) for rel, data, mode in scan("fish", FISH_CONFIG, skipped)}
        report_omissions(skipped)
        if not candidates:
            fail("No se encontró ningún ajuste exportable de Fish.")
        if len({rel.startswith(FISH_DATA + "/") for group, rel in (*known, *candidates) if group == "fish"}) > 1:
            fail("La ubicación de Fish cambió respecto a la captura. Revisa ambas ubicaciones.")
    elif component == "scripts":
        candidates = {(group, rel): None for group, names in SCRIPTS.items() for rel in names}
    else:
        candidates = {("caelestia", rel): None for rel in (ECO_SERVICE, ECO_HELPER)}
    additions = []
    paths = []
    omitted = []
    for (group, rel), contents in candidates.items():
        name = key_for(group, rel)
        path = repo / name
        clean_parts(repo, path)
        target = kind(path)
        if (group, rel) in known:
            if target != "file":
                fail("El manifiesto ya contiene este archivo, pero falta en la captura: " + name)
            if rel == ECO_HELPER and not known[group, rel]["modo"] & stat.S_IXUSR:
                fail("El modo registrado para eco-mode no permite ejecutarlo.")
            # Si el proceso se interrumpió después de guardar el manifiesto,
            # puede quedar el archivo nuevo sin añadir al índice.
            if not git_text(repo, "ls-files", "--", name):
                paths.append(name)
            continue
        if target not in {"file", "missing"}:
            fail("Ruta especial en la captura: " + name)
        if contents is None:
            skipped = []
            rows = list(scan(group, rel, skipped)) if kind(HOME / rel) != "dir" else []
            if len(rows) != 1 or rows[0][0] != rel:
                reason = skipped[0][0] if skipped else "ausente o no es un archivo regular"
                if component == "scripts" and target == "missing":
                    omitted.append((reason, name))
                    print(f"Omitido {rel} ({reason}).")
                    continue
                fail(f"No se pudo incorporar {rel} ({reason}).")
            _, data, mode = rows[0]
        else:
            data, mode = contents
        if target == "file" and path.read_bytes() != data:
            fail("La copia local contiene otra versión. Revisa " + name)
        paths.append(name)
        additions.append((group, rel, data, mode))

    # Primero validamos los archivos. Una interrupción antes de escribir el
    # manifiesto deja copias que se pueden reconocer por su contenido al reintentar.
    report_omissions(omitted)
    if len(omitted) == len(candidates):
        fail("No se encontró ningún script exportable.")
    document(repo)
    if additions:
        obj = json.loads(manifest_file.read_bytes())
        for group, rel, data, mode in additions:
            atomic(repo / key_for(group, rel), data, 0o755 if mode & 0o111 else 0o644)
            obj["archivos"].append({"grupo": group, "ruta": rel, "modo": mode})
        save_json(manifest_file, obj)
    git_run(repo, "add", "--", "kaelestia.json", *paths)
    if component == "scripts":
        print(f"Scripts incluidos: {len(candidates) - len(omitted)} de {len(candidates)}.")
    else:
        print("Fish incluido." if component == "fish" else "Eco incluido.")
    print(f"{len(entries) + len(additions)} archivos de configuración en {repo}.")

TARGET = "TheDeths/kaelestia"
API = "repos/" + TARGET

def git_run(repo, *args, check=True, capture=True):
    result = subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=capture)
    if check and result.returncode:
        fail((result.stderr or "").strip() or "Falló Git: " + args[0])
    return result

def git_text(repo, *args):
    return git_run(repo, *args).stdout.strip()

def gh_run(repo, *args, check=True):
    if not shutil.which("gh"):
        fail("Instala GitHub CLI con sudo pacman -S github-cli y ejecuta gh auth login.")
    p = subprocess.run(["gh", *args], cwd=repo, text=True, capture_output=True,
                       env=dict(os.environ, GH_HOST="github.com", GH_PROMPT_DISABLED="1"))
    if check and p.returncode:
        fail(p.stderr.strip() or p.stdout.strip() or "Falló GitHub CLI.")
    return p

def api(repo, endpoint, optional=False):
    p = gh_run(repo, "api", "--hostname", "github.com", endpoint, check=False)
    if p.returncode:
        if optional and "(HTTP 404)" in p.stderr:
            return None
        fail(p.stderr.strip() or "GitHub no respondió.")
    return json.loads(p.stdout)

def remote_info(repo, create=False):
    obj = api(repo, API, optional=create)
    if obj is None:
        gh_run(repo, "repo", "create", TARGET, "--private")
        obj = api(repo, API)
    if not obj["private"] or obj["full_name"].casefold() != TARGET.casefold():
        fail("La publicación está configurada para el repositorio privado " + TARGET)
    return obj

def network_git(repo, *args):
    cmd = ["-c", "credential.https://github.com.helper=",
           "-c", "credential.https://github.com.helper=!gh auth git-credential", *args]
    result = git_run(repo, *cmd, check=False)
    if result.returncode:
        fail(result.stderr.strip() or "Falló la operación Git con el remoto.")
    return result.stdout.strip()

def origin(repo, add=False):
    remotes = git_text(repo, "remote").splitlines()
    if "origin" not in remotes:
        if remotes or not add:
            fail("Revisa git remote -v. Se necesita origin para " + TARGET)
        git_run(repo, "remote", "add", "origin", "https://github.com/" + TARGET + ".git")
    allowed = {"https://github.com/" + TARGET, "git@github.com:" + TARGET,
               "ssh://git@github.com/" + TARGET}
    for flag in [[], ["--push"]]:
        urls = git_text(repo, "remote", "get-url", *flag, "--all", "origin").splitlines()
        if len(urls) != 1 or urls[0].removesuffix(".git").casefold() not in {u.casefold() for u in allowed}:
            fail("El remoto origin no corresponde a " + TARGET)

def validate_index(repo):
    if git_text(repo, "rev-parse", "--show-toplevel") != str(repo):
        fail("La carpeta indicada debe ser la raíz de la captura.")
    expected = {key_for(e["grupo"], e["ruta"]) for e in manifest(repo)}
    expected.update(set(DOCUMENTS) | {"kaelestia.py", "kaelestia.json", ".gitignore", "instalar.sh", "recuperar.sh"})
    for name in ["repositorios", "externos"]:
        rel = f"paquetes/{name}.txt"
        if (repo / rel).is_file():
            expected.add(rel)
    tracked = set(git_run(repo, "ls-files", "-z").stdout.split("\0")) - {""}
    if tracked != expected:
        fail("El índice no corresponde al manifiesto y las guías. Revisa git diff --cached o ejecuta documentar.")
    if git_run(repo, "diff", "--quiet", "--", check=False).returncode:
        fail("Hay cambios sin preparar. Revísalos con git diff.")
    if git_text(repo, "symbolic-ref", "--short", "HEAD") != "main":
        fail("Selecciona la rama main de la captura antes de publicar.")

def publish(repo):
    repo = repo.resolve()
    validate_index(repo)
    account = api(repo, "user")
    if account["login"].casefold() != TARGET.split("/")[0].casefold():
        fail("Selecciona la cuenta TheDeths en gh antes de publicar.")
    remote_info(repo, create=True)
    origin(repo, add=True)
    heads = network_git(repo, "ls-remote", "--heads", "origin")
    has_local = git_run(repo, "rev-parse", "--verify", "--quiet", "HEAD", check=False).returncode == 0
    if heads:
        if not any(line.endswith("\trefs/heads/main") for line in heads.splitlines()):
            fail("El remoto contiene otras ramas pero falta main. Revisa su contenido.")
        network_git(repo, "fetch", "--no-tags", "origin", "refs/heads/main:refs/remotes/origin/main")
        upstream = "refs/remotes/origin/main"
        if not has_local:
            seed = set(git_run(repo, "ls-tree", "--name-only", "-r", "-z", upstream).stdout.split("\0")) - {""}
            allowed = set(DOCUMENTS) | {"kaelestia.py", ".gitignore", "instalar.sh", "recuperar.sh"}
            if seed != allowed or git_run(repo, "diff", "--cached", "--quiet", upstream, "--", *sorted(seed), check=False).returncode:
                fail("La rama remota contiene cambios distintos de la plantilla. Consérvalos y revisa las diferencias en un clon.")
            # El índice contiene la captura revisada. Damos a la rama inicial el padre de la plantilla.
            git_run(repo, "update-ref", "refs/heads/main", git_text(repo, "rev-parse", upstream), "0" * 40)
        elif git_run(repo, "merge-base", "--is-ancestor", upstream, "HEAD", check=False).returncode:
            fail("Los historiales han divergido. Revisa git log --all antes de publicar.")
    elif has_local and git_text(repo, "rev-list", "--count", "HEAD") != "1":
        fail("Hay un historial local previo. Revisa los commits antes de publicarlos en un repositorio nuevo.")
    if git_run(repo, "diff", "--cached", "--quiet", check=False).returncode:
        name = account["login"]
        email = f"{int(account['id'])}+{name}@users.noreply.github.com"
        git_run(repo, "-c", "user.name=" + name, "-c", "user.email=" + email,
                "commit", "-qm", "Guardar configuración revisada de Kaelestia")
    network_git(repo, "push", "--set-upstream", "origin", "refs/heads/main:refs/heads/main")
    print("Configuración publicada en https://github.com/" + TARGET)

def notes_for(changelog, tag):
    sections = re.split(r"(?m)^##[ \t]+(.+?)[ \t]*$", changelog)
    notes = [body.strip() for title, body in zip(sections[1::2], sections[2::2]) if title.strip() == tag]
    if len(notes) != 1 or not notes[0]:
        fail(f"Añade una sección única «## {tag}» con sus notas en CHANGELOG.md.")
    return notes[0]

def release(repo, tag):
    repo = repo.resolve()
    if not re.fullmatch(r"v(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", tag, re.ASCII):
        fail("Usa una etiqueta como v0.1.0.")
    remote_info(repo)
    origin(repo)
    if git_text(repo, "status", "--porcelain", "--untracked-files=normal"):
        fail("Revisa y confirma los cambios pendientes antes de crear la release.")
    commit = git_text(repo, "rev-parse", "HEAD")
    tagref = "refs/tags/" + tag
    tags = network_git(repo, "ls-remote", "origin", tagref, tagref + "^{}")
    refs = {ref: sha for sha, ref in (item.split("\t") for item in tags.splitlines())}
    tagged = refs.get(tagref + "^{}", refs.get(tagref))
    if tagged and tagged != commit:
        fail(f"{tag} ya apunta a otro commit. Elige una versión nueva.")
    head = api(repo, API + "/git/ref/heads/main")["object"]["sha"]
    if not tagged and head != commit:
        fail("Sube primero el commit a main. La release debe identificar el contenido publicado.")
    notes = notes_for(git_run(repo, "show", "HEAD:CHANGELOG.md").stdout, tag)
    code = subprocess.check_output(["git", "-C", str(repo), "show", "HEAD:kaelestia.py"])
    assets = {"kaelestia.py": code, "SHA256SUMS": (digest(code) + "  kaelestia.py\n").encode()}
    with tempfile.TemporaryDirectory(prefix="kaelestia-release-") as tmp:
        work = Path(tmp)
        notes_path = work / "notas.md"
        notes_path.write_text(notes + "\n", encoding="utf-8")
        for name, data in assets.items():
            (work / name).write_bytes(data)
        if not tagged:
            network_git(repo, "push", "origin", commit + ":" + tagref)
        info = api(repo, API + "/releases/tags/" + tag, optional=True)
        if info is None:
            # Las releases en borrador pueden faltar en el endpoint por etiqueta.
            drafts = gh_run(repo, "release", "list", "--repo", TARGET, "--limit", "100",
                            "--json", "tagName,isDraft").stdout
            if not any(row["tagName"] == tag and row["isDraft"] for row in json.loads(drafts)):
                gh_run(repo, "release", "create", tag, "--repo", TARGET, "--draft", "--verify-tag",
                       "--target", commit, "--title", "Kaelestia " + tag, "--notes-file", str(notes_path))
        def view():
            r = gh_run(repo, "release", "view", tag, "--repo", TARGET, "--json", "isDraft,body,assets,url")
            return json.loads(r.stdout)
        def verify(info):
            names = {a["name"] for a in info["assets"]}
            if (info["body"] or "").strip().replace("\r\n", "\n") != notes or names - assets.keys():
                fail("La release contiene notas o adjuntos distintos. Revisa la versión en GitHub.")
            for name in sorted(names):
                downloaded = work / ("verificado-" + name)
                downloaded.unlink(missing_ok=True)
                gh_run(repo, "release", "download", tag, "--repo", TARGET, "--pattern", name, "--output", str(downloaded))
                if downloaded.read_bytes() != assets[name]:
                    fail("El adjunto publicado difiere del commit: " + name)
            return assets.keys() - names
        info = view()
        missing = verify(info)
        if missing:
            if not info["isDraft"]:
                fail("La release publicada está incompleta. Revisa sus adjuntos.")
            gh_run(repo, "release", "upload", tag, "--repo", TARGET, *[str(work / n) for n in sorted(missing)])
            if verify(view()):
                fail("Quedaron adjuntos pendientes.")
        if info["isDraft"]:
            gh_run(repo, "release", "edit", tag, "--repo", TARGET, "--draft=false", "--verify-tag")
        final = view()
        if final["isDraft"] or {a["name"] for a in final["assets"]} != set(assets):
            fail("GitHub aún no confirma la publicación de la release.")
        print(final["url"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="accion", required=True)
    commands.add_parser("inventario", help="muestra nombres de componentes y distribución")
    for action in ["preparar", "instalar", "recuperar", "paquetes", "publicar", "documentar", "completar-eco", "completar-fish", "completar-scripts", "release"]:
        p = commands.add_parser(action)
        default = SOURCE.parent if action == "release" and (SOURCE.parent / "CHANGELOG.md").is_file() else DEFAULT_REPO
        p.add_argument("--repo", type=Path, default=default)
        if action in {"preparar", "instalar", "recuperar"}:
            p.add_argument("--sistema", action="store_true", help="incluye/aplica la selección administrativa")
        if action == "preparar":
            p.add_argument("--omitir", action="append", default=[], metavar="PATRÓN")
            p.add_argument("--paquetes", action="store_true", help="incluye nombres de paquetes explícitos de pacman")
        if action in {"instalar", "recuperar"}:
            p.add_argument("--ver", action="store_true", help="muestra los cambios previstos")
        if action == "release":
            p.add_argument("etiqueta", help="etiqueta de versión, por ejemplo v0.1.0")
        if action == "instalar":
            p.add_argument("--solo", choices=[g for g in GROUPS if g != "sistema"])
    args = parser.parse_args()
    if args.accion == "inventario":
        inventory()
        return
    if args.accion == "preparar":
        if os.geteuid() == 0:
            fail("Ejecuta preparar con tu usuario habitual, sin sudo.")
        prepare(args)
        return
    if args.accion == "documentar":
        document(args.repo)
        return
    if args.accion in {"completar-fish", "completar-eco", "completar-scripts"}:
        if os.geteuid() == 0:
            fail(f"Ejecuta {args.accion} con tu usuario habitual, sin sudo.")
        with locked(LOCAL):
            complete_component(args.repo, args.accion.removeprefix("completar-"))
        return
    if args.accion == "release":
        release(args.repo, args.etiqueta)
        return
    if args.accion == "publicar":
        publish(args.repo)
        return
    if args.accion == "paquetes":
        install_packages(args.repo)
        return
    if args.sistema and getattr(args, "solo", None):
        fail("--solo selecciona componentes de usuario.")
    if args.sistema and not args.ver and os.geteuid() != 0:
        fail("Usa sudo para modificar la configuración del sistema.")
    if not args.sistema and os.geteuid() == 0:
        fail("Ejecuta esta operación de usuario sin sudo.")
    base, state = (Path("/"), SYSTEM_STATE) if args.sistema else (HOME, LOCAL)
    def run():
        if args.accion == "instalar":
            install(args, base, state)
        else:
            last = next(revisions(state), None)
            if last:
                restore(*last, base, args.ver)
            else:
                print("No hay instalaciones pendientes de recuperar.")
    if args.ver:
        run()
    else:
        with locked(state):
            run()

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        print("Kaelestia:", exc, file=sys.stderr)
        sys.exit(1)
