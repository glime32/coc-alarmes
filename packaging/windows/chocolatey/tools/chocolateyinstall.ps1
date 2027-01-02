$ErrorActionPreference = 'Stop'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Definition

Install-ChocolateyZipPackage -PackageName 'coc-alarmes' -UnzipLocation $dir `
    -Url64bit 'https://github.com/glime32/coc-alarmes/releases/download/v1.1.0/coc-alarmes-1.1.0-windows-x64.zip' `
    -Checksum64 'WINSHA256' -ChecksumType64 'sha256'

# only the launcher gets a Start menu entry; no shims for the bundled tools
Get-ChildItem $dir -Recurse -Include *.exe | ForEach-Object { New-Item "$($_.FullName).ignore" -ItemType File -Force | Out-Null }
Install-ChocolateyShortcut -ShortcutFilePath (Join-Path ([Environment]::GetFolderPath('Programs')) 'CoC Alarmes.lnk') `
    -TargetPath (Join-Path $dir 'coc-alarmes\coc-alarmes.exe')
