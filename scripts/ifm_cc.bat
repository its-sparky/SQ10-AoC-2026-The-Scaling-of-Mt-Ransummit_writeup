@echo off
if not exist C:\Windows\Temp\ifmcc mkdir C:\Windows\Temp\ifmcc
ntdsutil "ac i ntds" "ifm" "create full C:\Windows\Temp\ifmcc" q q
echo IFMCC_DONE > C:\Windows\Temp\ifmcc_done.txt
