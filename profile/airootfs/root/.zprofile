# Live DCOS: open the desktop on the first screen.
# Add "dcos.nodesktop" to the boot options to stay in the text console.
if [ -z "$WAYLAND_DISPLAY" ] && [ "$(tty)" = /dev/tty1 ] && ! grep -qw dcos.nodesktop /proc/cmdline; then
  dcos-session
  echo "The DCOS desktop closed. Type dcos-session to start it again."
fi
