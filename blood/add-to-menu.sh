#!/bin/sh
# Adds the Virtual Hand Interface with its icon to your applications menu. The dock shows the icon
# then too. Run it again if you move this folder.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
apps=${XDG_DATA_HOME:-$HOME/.local/share}/applications
# Wayland finds the entry of a window by this file name, X11 by StartupWMClass.
entry=$apps/virtual-hand-interface.desktop
mkdir -p "$apps"
cat >"$entry" <<D
[Desktop Entry]
Type=Application
Name=Virtual Hand Interface
Comment=Shows two hands that MyoGestic moves
Exec="$here/VHI.x86_64"
Icon=$here/icon.png
Categories=Science;
StartupWMClass=VHI.x86_64
D
echo "Added: $entry"
