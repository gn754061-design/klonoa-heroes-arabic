import hashlib
a = open('build/recon/bp/menu_4.bp', 'rb').read()
b = open('build/recon/bp/menu_4.recomp', 'rb').read()
print('orig', len(a), hashlib.sha256(a).hexdigest()[:16])
print('recomp', len(b), hashlib.sha256(b).hexdigest()[:16])
print('identical', a == b)
