# Revisar y publicar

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
