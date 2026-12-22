#!/usr/bin/env python3
"""Reconstruct the vault key from recovered shards 1-3 and POST /unlock via Squid."""
import json
import time
import urllib.error
import urllib.request

PROXY = 'http://192.168.140.250:8080'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY}))
VAULT = 'http://192.168.140.46:8080'

S1 = bytes.fromhex('[redacted]')  # summit-vault shard 1, x=1
S2 = bytes.fromhex('[redacted]')  # summit-sign shard 2, x=2
S3 = bytes.fromhex('[redacted]')  # summit-sql shard 3, x=3

# Common irreducible polynomials for GF(256), starting with AES.
POLYS = [
    0x11b, 0x11d, 0x12b, 0x12d, 0x139, 0x13f, 0x14d, 0x15f,
    0x163, 0x165, 0x169, 0x171, 0x177, 0x17b, 0x187, 0x18b,
    0x18d, 0x19f, 0x1a3, 0x1a9, 0x1b1, 0x1bd, 0x1c3, 0x1cf,
    0x1d7, 0x1dd, 0x1e7, 0x1f3, 0x1f5, 0x1f9,
]


def gmul(a, b, poly):
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= poly & 0xFF
        b >>= 1
    return r


def ginv(a, poly):
    if a == 0:
        raise ZeroDivisionError
    r = 1
    e = 254
    while e:
        if e & 1:
            r = gmul(r, a, poly)
        a = gmul(a, a, poly)
        e >>= 1
    return r


def lagrange_at0(points, poly):
    out = bytearray(len(points[0][1]))
    for k in range(len(out)):
        acc = 0
        for i, (xi, yi) in enumerate(points):
            num = 1
            den = 1
            for j, (xj, _) in enumerate(points):
                if i == j:
                    continue
                num = gmul(num, xj, poly)
                den = gmul(den, xi ^ xj, poly)
            acc ^= gmul(yi[k], gmul(num, ginv(den, poly), poly), poly)
        out[k] = acc
    return bytes(out)


def post_unlock(key_hex):
    data = json.dumps({'key': key_hex}).encode()
    req = urllib.request.Request(VAULT + '/unlock', data=data, headers={'Content-Type': 'application/json'})
    try:
        with opener.open(req, timeout=20) as r:
            return r.status, r.read(4000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read(2000).decode('utf-8', 'replace')
    except Exception as e:
        return 0, 'ERR ' + repr(e)


def main():
    # Primary mapping: shard IDs 1,2,3 are x=1,2,3.
    tried = set()
    for poly in POLYS:
        key = lagrange_at0([(1, S1), (2, S2), (3, S3)], poly)
        kh = key.hex()
        if kh in tried:
            continue
        tried.add(kh)
        status, body = post_unlock(kh)
        print(f'poly={hex(poly)} key={kh} -> HTTP {status} {body[:1000]}', flush=True)
        low = body.lower().replace(' ', '')
        if '"ok":true' in low or 'thm{' in low:
            print('SUCCESS_POLY', hex(poly), flush=True)
            print('SUCCESS_BODY', body, flush=True)
            return
        time.sleep(0.2)
    print('No common-poly hit with x=1,2,3.')


if __name__ == '__main__':
    main()
