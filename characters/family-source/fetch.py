import subprocess,concurrent.futures,pathlib,hashlib,sys
def fetch(p):
    t=p.read_bytes()
    if not t.startswith(b'version https://git-lfs'):
        q=pathlib.Path('tex')/p.name;q.parent.mkdir(exist_ok=True);q.write_bytes(t);return
    if t.startswith(b'version https://git-lfs'):
        url='https://media.githubusercontent.com/media/dmaugis/makehuman-py3-assets/2f4033a364a7e97479e17ed630ccb999395730c6/'+p.as_posix().split('assets/')[1]
        data=subprocess.check_output(['curl','--max-time','55','--retry','2','-fsSL',url])
        if hashlib.sha256(data).hexdigest().encode() in t:
            q=pathlib.Path('tex')/p.name;q.parent.mkdir(exist_ok=True);q.write_bytes(data);print(str(p),len(data))
        else:print('invalid',p)
with concurrent.futures.ThreadPoolExecutor(5) as e:list(e.map(fetch,[pathlib.Path(x) for x in sys.argv[1:]]))
