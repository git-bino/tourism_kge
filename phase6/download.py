from urllib.request import urlopen
from pathlib import Path
from hashlib import sha256
url='https://schema.org/version/30.1/schemaorg-current-https.ttl'
data=urlopen(url,timeout=60).read()
if sha256(data).hexdigest()!='7f15ca89398c4f235f478a4b3b8d1f975d63c5a860b77c8a8fce01f791b7ae2f':
    raise ValueError('Unexpected Schema.org file content')
Path('schemaorg-current-https.ttl').write_bytes(data)
