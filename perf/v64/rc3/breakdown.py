"""Insert only local measurement markers into a diagnostic copy of the verified plan."""
from hashlib import sha256
from pathlib import Path
import sys
from prepare import change

folder = Path(sys.argv[1])/'course/linux'
source = (folder/'profiles.mjs').read_text()
if sha256(source.encode()).hexdigest()!='955ea2f1b847bcffb5a2e72d5fbd60338151907f76c93a269160527d40c4a331':
    raise ValueError('Wrong profiled loader')
image = (folder/'mounts.cpio').read_bytes()
pin = sha256(image).hexdigest()
source = change(source,'loglevel=5','loglevel=7 earlyprintk=serial,ttyS0,115200')
source = change(source,'    const load = () => read(',
                "    if (name==='boot.cpio') return read('./mounts.cpio','"+pin+"');\n    const load = () => read(")
source = change(source,'    if (!speculative) used.add(i);',
                '''    if (!speculative && i && !used.has(i)) globalThis.onDiskDemand?.(name,i);
    if (!speculative) used.add(i);''')
(folder/'breakdown.mjs').write_text(source)
