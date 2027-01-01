if { [ "$(id -un)" = murshid-os ] || { [ -e /etc/murshid-installed ] && [ "$(id -u)" -ge 1000 ]; }; } && [ "$(tty 2>/dev/null)" = /dev/tty1 ] && [ -z "$WAYLAND_DISPLAY" ]; then
    umask 077
    export LANG=${LANG:-C.UTF-8} XDG_CURRENT_DESKTOP=labwc XDG_SESSION_TYPE=wayland
    if [ -r "$HOME/.config/murshid-os/locale" ]; then
        locale_name=$(cat "$HOME/.config/murshid-os/locale")
        locale_dir="$HOME/.config/murshid-os/locales"
        if printf '%s\n' "$locale_name" | LC_ALL=C grep -Eq '^(C|[a-z]{2,3}(_[A-Z]{2})?)\.UTF-8(@[a-z]+)?$' &&
                [ -f "$locale_dir/$locale_name/LC_IDENTIFICATION" ]; then
            export LOCPATH="$locale_dir"
            export LANG="$locale_name" LC_ALL="$locale_name" LANGUAGE="$(printf '%s' "$locale_name" | sed 's/[.]UTF-8//')"
        fi
        unset locale_name locale_dir
    fi
    export HERMES_SKIP_UPDATE_CHECK=1
    export XDG_SESSION_DESKTOP=labwc XDG_DATA_DIRS=/usr/local/share:/usr/share
    export PATH="/usr/local/bin:$PATH" BROWSER=/usr/local/bin/murshid-os-browser
    export HERMES_WEBAPP_DIST=/opt/hermes/apps/desktop/dist-webapp
    export MURSHID_COMPANION=/usr/local/bin/webbrain-companion
    export GTK_THEME=Adwaita:dark
    if [ -e /run/murshid-os-direct ] || grep -qw 'murshid-os.software' /proc/cmdline; then
        export WLR_RENDERER=pixman WLR_NO_HARDWARE_CURSORS=1 LIBGL_ALWAYS_SOFTWARE=1
    fi
    printf '\033[2J\033[H\n      Murshid OS     /     Starting your session…\n'
    mkdir -p "$HOME/.config"
    # Real GPUs may still be loading firmware when tty1 opens.
    attempts=0
    if [ "$(uname -m)" = x86_64 ]; then
        while ! ls /dev/dri/card[0-9]* >/dev/null 2>&1 && [ "$attempts" -lt 50 ]; do
            sleep 0.2
            attempts=$((attempts + 1))
        done
        if [ "$attempts" -eq 50 ]; then
            printf 'No DRM card after 10 seconds. Opening the debug session.\n'
        fi
    fi
    if [ "$attempts" -eq 50 ] || grep -qw 'murshid-os.debug' /proc/cmdline; then
        log="${XDG_RUNTIME_DIR:-$HOME}/murshid-os-desktop.log"
        if [ ! -e "$log" ]; then
            {
                if command -v lspci >/dev/null; then
                    lspci -nnk | grep -A3 -Ei 'VGA compatible|3D controller|Display controller'
                fi
                ls -l /dev/dri /sys/class/drm
                dbus-run-session -- labwc
            } 2>&1 | tee "$log"
            printf '\nMurshid OS desktop ended once. Its full log is above and in %s\n' "$log"
        else
            printf '\nMurshid OS debug shell. The desktop already ran this boot; its log is %s\n' "$log"
        fi
        exec bash
    fi
    if [ -S "$XDG_RUNTIME_DIR/bus" ]; then
        export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
        exec labwc >"$XDG_RUNTIME_DIR/desktop.log" 2>&1
    else
        exec dbus-run-session -- labwc >"$XDG_RUNTIME_DIR/desktop.log" 2>&1
    fi
fi
