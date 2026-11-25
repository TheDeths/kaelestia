---@module 'hl'
-- ==============================================================================
--  hyprland-prueba.lua  -  BORRADOR DE PRUEBA (migracion desde hyprland.conf)
-- ==============================================================================
--  Origen: borradores de hyprconf2lua v1.8.1 (hyprland.conf, custom/keybinds.conf,
--  custom/windowrules.conf) unidos en UN solo archivo, en el mismo orden en que
--  el .conf los cargaba (las reglas de ventana al final).
--
--  CAMBIOS RESPECTO A LA SALIDA DEL CONVERSOR (todos marcados con "CAMBIO"):
--   - class.* = true            -> class = ".*"   (era error de sintaxis)
--   - local_var_mainMod         -> mainMod         (variable inexistente)
--   - F6/F8/F9                  -> funciones con hl.monitor (hyprctl keyword
--                                  se rechaza en modo Lua)
--   - SUPER+V                   -> float({ action = "toggle" }) (como el ejemplo
--                                  oficial)
--   - SUPER+M (plan B)          -> hyprctl dispatch 'hl.dsp.exit()' (idem)
--   - SUPER+CTRL+D              -> hl.dsp.workspace.toggle_special()
--   - WLR_NO_HARDWARE_CURSORS   -> "1" (texto, como en el .conf)
--
--  NO ACTIVAR sin snapshot: con copiar esto como ~/.config/hypr/hyprland.lua,
--  Hyprland lo carga EN LUGAR del .conf en el siguiente inicio.
--  Marcas "VERIFICAR" = cosas que solo se confirman al cargarlo de verdad.
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- 1. VARIABLES
-- ------------------------------------------------------------------------------
local mainMod = "SUPER"

-- ------------------------------------------------------------------------------
-- 2. MONITOR (HDMI-A-1, modo por defecto ~84 Hz)
-- ------------------------------------------------------------------------------
hl.monitor({
    output   = "HDMI-A-1",
    mode     = "modeline 196.25 1920 1968 2000 2080 1080 1083 1088 1124 +hsync -vsync",
    position = "0x0",
    scale    = 1,
})

-- F6 / F8 / F9: cambian el modo al vuelo (no se guardan; al recargar vuelve el
-- modo de arriba).
-- CAMBIO + VERIFICAR: hl.bind acepta funciones (confirmado en la wiki), pero que
-- hl.monitor aplique el cambio en caliente desde un atajo solo se sabe probando.

-- Super + F6: 1600x900 a 60 Hz.
hl.bind(mainMod .. " + F6", function()
    hl.monitor({ output = "HDMI-A-1", mode = "1600x900@60", position = "0x0", scale = 1 })
end)

-- Super + F8: 1600x900 a ~84 Hz.
hl.bind(mainMod .. " + F8", function()
    hl.monitor({
        output   = "HDMI-A-1",
        mode     = "modeline 138.50 1600 1648 1680 1760 900 903 908 937 +hsync -vsync",
        position = "0x0",
        scale    = 1,
    })
end)

-- Super + F9: 1920x1080 a ~84 Hz, y tras 1 s reaplica el contraste del monitor.
hl.bind(mainMod .. " + F9", function()
    hl.monitor({
        output   = "HDMI-A-1",
        mode     = "modeline 196.25 1920 1968 2000 2080 1080 1083 1088 1124 +hsync -vsync",
        position = "0x0",
        scale    = 1,
    })
    hl.exec_cmd("sleep 1 && ddcutil setvcp 12 70")
end)

-- ------------------------------------------------------------------------------
-- 3. VARIABLES DE ENTORNO
-- ------------------------------------------------------------------------------
-- GB_ALLOCATOR: probable errata de GBM_ALLOCATOR; se conserva igual que en el .conf.
hl.env("GB_ALLOCATOR", "gbm")
hl.env("__GLX_VENDOR_LIBRARY_NAME", "mesa")
-- Probablemente sin efecto (era de wlroots). CAMBIO: valor como texto.
hl.env("WLR_NO_HARDWARE_CURSORS", "1")
-- Duplicada en el .conf original (inofensivo); se conservan ambas.
hl.env("QS_ICON_THEME", "breeze")
hl.env("QS_ICON_THEME", "breeze")

-- ------------------------------------------------------------------------------
-- 4. APARIENCIA
-- ------------------------------------------------------------------------------
-- Opacidad: la regla de Kitty va DESPUES de la general para anularla.
-- CAMBIO: class = ".*" (el conversor generaba sintaxis invalida).
-- VERIFICAR: formato de opacity = { 0.95, "override", 0.95, "override" }.
hl.window_rule({
    name  = "opacity_0_95_overrid_116",
    match = { class = ".*" },
    opacity = "0.95 override 0.95 override",
})

hl.window_rule({
    name  = "opacity_1_0_override_118",
    match = { class = "kitty" },
    opacity = "1.0 override 1.0 override",
})

-- Blur: hay DOS bloques; como el ultimo gana, el efectivo es size = 8.
hl.config({
    decoration = {
        blur = { enabled = true, size = 3, passes = 1 },
    },
})

hl.config({
    decoration = {
        blur = { enabled = true, size = 3, passes = 1 },
    },
})

-- VERIFICAR: tipo de direct_scanout (0 en el .conf; en Lua podria exigir false).
hl.config({
    render = {
        direct_scanout = 0,
    },
})

-- ------------------------------------------------------------------------------
-- 5. ATAJOS BASICOS
-- ------------------------------------------------------------------------------
-- SUPER+Q: terminal.
hl.bind(mainMod .. " + Q", hl.dsp.exec_cmd("kitty"))

-- SUPER+C: cerrar ventana activa.
hl.bind(mainMod .. " + C", hl.dsp.window.close())

-- SUPER+M: cerrar sesion (hyprshutdown si existe; si no, exit).
-- CAMBIO: plan B con la sintaxis Lua (igual que el ejemplo oficial).
hl.bind(mainMod .. " + M", hl.dsp.exec_cmd("command -v hyprshutdown >/dev/null 2>&1 && hyprshutdown || hyprctl dispatch 'hl.dsp.exit()'"))

-- SUPER+E: gestor de archivos.
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd("dolphin"))

-- SUPER+V: alternar flotante/mosaico.
-- CAMBIO: { action = "toggle" } como en el ejemplo oficial.
hl.bind(mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }))

-- SUPER+R: lanzador hyprlauncher.
-- (El dashboard de Caelestia estaba tambien en SUPER+R; ya lo moviste a SUPER+D.)
hl.bind(mainMod .. " + R", hl.dsp.exec_cmd("hyprlauncher"))

-- ------------------------------------------------------------------------------
-- 6. ATAJOS PERSONALIZADOS (antes custom/keybinds.conf)
-- ------------------------------------------------------------------------------
-- Shell de Caelestia (paneles).
hl.bind(mainMod .. " + X", hl.dsp.exec_cmd("caelestia shell drawers toggle bar"))
hl.bind(mainMod .. " + Y", hl.dsp.exec_cmd("caelestia shell drawers toggle osd"))
-- SUPER+D: dashboard de Caelestia (antes SUPER+R; cambiado por ti en keybinds.conf).
hl.bind(mainMod .. " + D", hl.dsp.exec_cmd("caelestia shell drawers toggle dashboard"))
hl.bind(mainMod .. " + Z", hl.dsp.exec_cmd("caelestia shell drawers toggle launcher"))
hl.bind(mainMod .. " + S", hl.dsp.exec_cmd("caelestia shell drawers toggle session"))
hl.bind(mainMod .. " + A", hl.dsp.exec_cmd("caelestia shell drawers toggle utilities"))

-- Herramientas y scripts.
hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("~/.local/bin/noctalia/screenshot"))
hl.bind("SUPER + SHIFT + C", hl.dsp.exec_cmd("~/.local/bin/noctalia/color-picker"))
hl.bind(mainMod .. " + U", hl.dsp.exec_cmd("uuctl"))
hl.bind(mainMod .. " + L", hl.dsp.exec_cmd("~/.local/bin/toggle_focus.sh"))

-- Foco entre ventanas.
hl.bind("SUPER + left",  hl.dsp.focus({ direction = "left" }))
hl.bind("SUPER + right", hl.dsp.focus({ direction = "right" }))
hl.bind("SUPER + up",    hl.dsp.focus({ direction = "up" }))
hl.bind("SUPER + down",  hl.dsp.focus({ direction = "down" }))

-- Cambiar de workspace (SUPER + 1..0; la tecla 0 va al 10) y mover la ventana
-- activa (SUPER+SHIFT + 1..0). Mismas llamadas que el conversor, en bucle.
for i = 1, 10 do
    local key = tostring(i % 10)
    hl.bind("SUPER + " .. key,           hl.dsp.focus({ workspace = i }))
    hl.bind("SUPER + SHIFT + " .. key,   hl.dsp.window.move({ workspace = i }))
end

-- Acciones sobre la ventana.
-- SUPER+CTRL+P: fijar (pin) ventana flotante en todos los workspaces.
hl.bind("SUPER + CTRL + P", hl.dsp.window.pin())
-- SUPER+CTRL+C: centrar (script propio).
hl.bind("SUPER + CTRL + C", hl.dsp.exec_cmd("~/.local/bin/noctalia/center-window"))
-- SUPER+CTRL+D: mostrar/ocultar el workspace especial.
-- CAMBIO + VERIFICAR: el conversor no lo tradujo. Sin argumento es lo que usa
-- el codigo de otra herramienta para el especial por defecto; la wiki documenta
-- toggle_special(nombre).
hl.bind("SUPER + CTRL + D", hl.dsp.workspace.toggle_special())
-- SUPER+SHIFT+D: enviar la ventana al workspace especial sin seguirla.
-- VERIFICAR: la wiki pide el prefijo "special:" para nombres; aqui va el defecto.
hl.bind("SUPER + SHIFT + D", hl.dsp.window.move({ workspace = "special", follow = false }))

-- Emergencia.
hl.bind("SUPER + SHIFT + K", hl.dsp.exec_cmd("pkill -f gpu-screen-recorder"))
-- Panico suave (panic-kit.py): reinicia grabadores, portales, audio y shell sin cerrar la sesion.
-- Si Hyprland murio: Ctrl+Alt+F3 y "recover-session". Si nada responde: Alt+SysRq R E I S U B.
hl.bind("SUPER + SHIFT + F12", hl.dsp.exec_cmd("~/.local/bin/panic-soft"))

-- Caps Lock / Num Lock -> avisan al shell de Caelestia para refrescar su estado.
-- ANTES: el shell los registraba solo, con "hyprctl keyword bindlni ..." (rechazado
-- en modo Lua). Los flags l,n,i = locked, non_consuming, ignore_mods.
-- Requiere la copia parcheada del shell (lua-kit.py activar), que desactiva el
-- registro dinamico. VERIFICAR: que el aviso de Caps/Num Lock siga apareciendo.
hl.bind("Caps_Lock", hl.dsp.global("caelestia:refreshDevices"),
    { locked = true, non_consuming = true, ignore_mods = true })
hl.bind("Num_Lock", hl.dsp.global("caelestia:refreshDevices"),
    { locked = true, non_consuming = true, ignore_mods = true })

-- ------------------------------------------------------------------------------
-- 7. REGLAS DE VENTANA (antes custom/windowrules.conf; van al final)
-- ------------------------------------------------------------------------------
-- Terminales siempre en mosaico.
hl.window_rule({
    name  = "tile_1_15",
    match = { class = "^(kitty|foot|alacritty|wezterm)$" },
    tile  = true,
})

-- Waypaper: flotante, 1000x180, en la posicion 300,700.
hl.window_rule({
    name  = "float_1_21",
    match = { class = "^(waypaper)$" },
    float = true,
})

hl.window_rule({
    name  = "size_1000_180_22",
    match = { class = "^(waypaper)$" },
    size  = { 1000, 180 },
})

hl.window_rule({
    name  = "move_300_700_23",
    match = { class = "^(waypaper)$" },
    move  = { 300, 700 },
})

-- ------------------------------------------------------------------------------
-- 8. AUTOARRANQUE (igual que los exec-once del .conf)
-- ------------------------------------------------------------------------------
hl.on("hyprland.start", function()
    hl.exec_cmd("caelestia shell")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("sleep 2 && ddcutil setvcp 12 70")
end)

-- Blur behind Caelestia shell panels (the shell used "hyprctl keyword", rejected in Lua mode)
-- Desenfoque tras los paneles del shell de Caelestia, controlado por el deslizador
-- de transparencia. El shell llama a caelestia_blur() con "hyprctl eval".
-- 101 reglas (ignore_alpha 0.00-1.00), todas desactivadas; solo se activa una.
caelestia_pool = {}
for i = 0, 100 do
    caelestia_pool[i] = hl.layer_rule({
        name         = "caelestia_drawers_blur_" .. i,
        match        = { namespace = "caelestia-drawers" },
        blur         = true,
        ignore_alpha = i / 100,
        enabled      = false,
    })
end

caelestia_blur_state = caelestia_blur_state or { enabled = true, alpha = 0.16, current = nil }

function caelestia_blur(enabled, alpha)
    local s = caelestia_blur_state
    if s.current ~= nil and caelestia_pool[s.current] ~= nil then
        caelestia_pool[s.current]:set_enabled(false)
        s.current = nil
    end
    s.enabled, s.alpha = enabled, alpha
    if enabled then
        local i = math.floor(alpha * 100 + 0.5)
        if i < 0 then i = 0 elseif i > 100 then i = 100 end
        caelestia_pool[i]:set_enabled(true)
        s.current = i
    end
end

caelestia_blur(caelestia_blur_state.enabled, caelestia_blur_state.alpha)

-- Prueba GPU (la Vega 10 se cuelga): video por CPU en apps Qt Multimedia. Quitar esta linea para volver.
hl.env("QT_FFMPEG_DECODING_HW_DEVICE_TYPES", ",")

-- Isla: ocultar/mostrar la pildora (island-kit). Quitar estas 2 lineas para deshacer.
hl.bind(mainMod .. " + I", hl.dsp.exec_cmd("qs -c caelestia ipc call island toggle"))
