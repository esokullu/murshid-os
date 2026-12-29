if [ "$(id -un)" = murshid-os ] && [ "$(tty 2>/dev/null)" = /dev/tty1 ] && [ -z "$WAYLAND_DISPLAY" ]; then
    umask 077
    export LANG=C.UTF-8 XDG_CURRENT_DESKTOP=labwc XDG_SESSION_TYPE=wayland
    export XDG_SESSION_DESKTOP=labwc XDG_DATA_DIRS=/usr/local/share:/usr/share
    export PATH="/usr/local/bin:$PATH" BROWSER=/usr/local/bin/murshid-os-browser
    export HERMES_WEBAPP_DIST=/opt/hermes/apps/desktop/dist-webapp
    export MURSHID_COMPANION=/usr/local/bin/webbrain-companion
    export GTK_THEME=Adwaita:dark
    if [ -e /run/murshid-os-direct ] || grep -qw 'murshid-os.software' /proc/cmdline; then
        export WLR_RENDERER=pixman WLR_NO_HARDWARE_CURSORS=1 LIBGL_ALWAYS_SOFTWARE=1
    fi
    printf '\033[2J\033[H\n      Murshid OS     /     Starting your live session…\n'
    mkdir -p "$HOME/.config"
    if [ -S "$XDG_RUNTIME_DIR/bus" ]; then
        export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
        exec labwc >"$XDG_RUNTIME_DIR/desktop.log" 2>&1
    else
        exec dbus-run-session -- labwc >"$XDG_RUNTIME_DIR/desktop.log" 2>&1
    fi
fi
