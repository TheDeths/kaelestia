function blur --description "Try Hyprland blur live: blur SIZE PASSES"
    hyprctl eval "hl.config({ decoration = { blur = { size = $argv[1], passes = $argv[2] } } })"
end
