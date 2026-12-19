# Run one of the scripts in this folder inside the aorta-openfoam Ubuntu system.
# usage: wsl.ps1 run.sh 3000 fresh
param([Parameter(Mandatory)][string]$Script, [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
$env:WSL_UTF8 = 1
Push-Location $PSScriptRoot
try { wsl.exe -d aorta-openfoam -u root -- bash "./$Script" @Rest } finally { Pop-Location }
