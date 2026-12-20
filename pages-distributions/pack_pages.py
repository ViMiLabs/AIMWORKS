"""Manual Pages job. Run in pages-distributions; never run ontology generators here."""
from pathlib import Path
import json, io, zipfile, tarfile, sys, stat, hashlib
def require(test,reason):
    if not test:raise ValueError(reason)
def pack(mode,root,dest):
    require(mode in ('publish','rollback','legacy'),'unsupported action')
    record=json.loads((root/'pins.json').read_bytes())[mode]
    path=root/record['file']
    require(path.parent==root and hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256'],'archive pin')
    with zipfile.ZipFile(path) as src,tarfile.open(dest,'x',format=tarfile.GNU_FORMAT) as tar:
        seen=set()
        count=0
        for item in src.infolist():
            k=item.filename
            parts=k.split('/')
            require(not (set(parts)&{'','.','..','.git','.github'}) and not any(c in k for c in ('\\',':','\n','\r')),'unsafe path')
            require(k.casefold() not in seen and stat.S_ISREG(item.external_attr>>16),'duplicate or non-regular file')
            seen.add(k.casefold())
            data=src.read(item)
            count+=len(data)
            require(count<1_000_000_000,'site size')
            member=tarfile.TarInfo('./'+k)
            member.size=len(data)
            member.mode=0o644
            tar.addfile(member,io.BytesIO(data))
        require(len(seen)==record['files'] and {'index.html','pages/explore.html','pemfc/.nojekyll','pemwe/.nojekyll','.nojekyll'}<=seen,'incomplete site')
if __name__=='__main__':
    pack(sys.argv[1],Path(__file__).resolve().parent,Path('artifact.tar'))
