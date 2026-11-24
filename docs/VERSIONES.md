# Publicar una release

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
