#!/bin/bash
# stops only our own cabin bakes (not the exterior's)
powershell -NoProfile -Command "Get-CimInstance Win32_Process | ? {\$_.Name -match 'blender|bash' -and \$_.CommandLine -match 'bake_all.sh|blender/cabin.py' -and \$_.CommandLine -notmatch 'stopbakes|powershell'} | % { \$h = \$_.CommandLine -match 'blender.exe' -and \$_.Name -match 'blender'; Stop-Process -Id \$_.ProcessId -Force -EA SilentlyContinue; if (\$h -and \$_.CommandLine -notmatch 'quick') { Remove-Item '$(cygpath -w "$(cd "$(dirname "$0")"; pwd)")\\.heavy.lock' -EA SilentlyContinue } }"
