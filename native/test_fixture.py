"""Keep identical ZIP bytes but avoid exponential overload resolution on Swift 6.2."""
from pathlib import Path
p=Path('Packages/AtelierKit/Tests/DownloadKitTests/DownloadKitTests.swift')
s=p.read_text()
a=s.index('\t\t\tbody += le32(')
b=s.index('\t\treturn body + central + end',a)
out=[]
for line in s[a:b].replace('\n\t\t\t+ ', ' + ').splitlines():
    if line.strip()=='}':
        out.append(line)
    else:
        if 'let end =' in line:
            out.append('\t\tvar end = Data()')
            line=line.replace('let end =','end +=')
        prefix,values=line.split(' += ')
        out.extend(prefix+' += '+part for part in values.split(' + '))
p.write_text(s[:a]+'\n'.join(out)+'\n'+s[b:])
