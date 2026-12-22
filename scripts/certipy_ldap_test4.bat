@echo off
del C:\Windows\Temp\certipy_ldap4.log 2>nul
del C:\Windows\Temp\certipy_ldap4_done.txt 2>nul
C:\Windows\Temp\winpy\py\python.exe -u C:\Windows\Temp\winpy\py\run_certipy_ldap4.py
echo DONE > C:\Windows\Temp\certipy_ldap4_done.txt
