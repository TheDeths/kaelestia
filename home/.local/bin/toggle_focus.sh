#!/bin/bash
# SUPER+L: alterna el bloqueo de los paneles que salen al pasar el raton (ver focus-lock.py).
# Los atajos de teclado siguen mostrando los paneles; no reinicia el shell ni toca shell.json.
exec caelestia shell focuslock toggle
