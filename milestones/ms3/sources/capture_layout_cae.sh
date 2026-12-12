#!/usr/bin/env bash
# Run inside xvfb-run -a -s '-screen 0 3000x950x24' or on a large X display.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence/images
tmp=$(mktemp -d)
cat > "$tmp/fit.rb" <<'RB'
mw = RBA::MainWindow.instance

mw.current_view.max_hier
mw.current_view.zoom_fit
RB
"${KLAYOUT_BIN:-klayout}" -rx -nc -ne -x layout/NEURON/NEURON.gds -rr "$tmp/fit.rb" > "$tmp/viewer.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in $(seq 1 40); do
    if xwininfo -root -tree | grep -qi 'KLayout.*NEURON'; then break; fi
    sleep .5
done
sleep 1
# Close KLayout's optional startup tip in this isolated Xvfb session.
python3 - <<'CAP'
import ctypes as c,subprocess as sp,time,re
x=c.CDLL('libX11.so.6')
x.XOpenDisplay.restype=c.c_void_p
d=c.c_void_p(x.XOpenDisplay(None))
tree=sp.check_output(['xwininfo','-root','-tree'],text=True)
tip=re.search(r'(0x[0-9a-f]+) "Tip"',tree)
if tip:
    xt=c.CDLL('libXtst.so.6')
    x.XSetInputFocus(d,int(tip[1],16),2,0)
    for state in (1,0):xt.XTestFakeKeyEvent(d,9,state,0)
    x.XSync(d,0)
    time.sleep(1)
main=re.search(r'(0x[0-9a-f]+) "KLayout.*NEURON',tree)
x.XMoveResizeWindow(d,int(main[1],16),0,0,2920,830)
x.XSync(d,0)
CAP
sleep 2
cat "$tmp/viewer.log"
xwininfo -root -tree | sed -n "1,17p"
wid=$(xwininfo -root -tree | awk '/KLayout.*NEURON/ && !seen++ {print $1}')
test -n "$wid"
import -window "$wid" evidence/images/NEURON_klayout.png
identify evidence/images/NEURON_klayout.png
