import re
d = open('/opt/mgba105/squashfs-root/usr/bin/mgba-qt', 'rb').read()
for pat in [b'screenshot', b'F12', b'Take &screenshot', b'screenshotPath']:
    print(pat.decode(), len(re.findall(re.escape(pat), d, re.I)))
