import pathlib,sys,hashlib,urllib.request,gzip,json
root=pathlib.Path(__file__).resolve().parents[1]; src=json.loads((root/'sources.json').read_text())
data=pathlib.Path(sys.argv[1]).resolve();data.mkdir(parents=True,exist_ok=True)
for item in src['inputs']+[src['college']]:
 f=data/item['filename']
 if not f.exists():
  if 'path' in item:
   u='https://raw.githubusercontent.com/SocioPatterns/sociopatterns.github.io/main/'+item['path']
   b=urllib.request.urlopen(u,timeout=120).read()
  else:
   try:b=gzip.decompress(urllib.request.urlopen(item['official_download'],timeout=120).read())
   except Exception:b=urllib.request.urlopen('https://raw.githubusercontent.com/aysedeniz09/IntroCSS/main/data/CollegeMsg.txt',timeout=120).read()
  if hashlib.sha256(b).hexdigest()!=item['sha256']:raise ValueError(f'download checksum mismatch: {f}')
  f.write_bytes(b)
 if hashlib.sha256(f.read_bytes()).hexdigest()!=item['sha256']:raise ValueError(f'input checksum mismatch: {f}')
 print('verified',f)
