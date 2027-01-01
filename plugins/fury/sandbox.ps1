<#
Essaie un paquet dans le Bac a sable Windows et rend le resultat du script d'essai.

  -Package     dossier du paquet, vu en lecture seule dans C:\paquet
  -TestScript  script PowerShell d'essai ; un code de sortie non nul ou une erreur terminante = echec
               (commencer le script par $ErrorActionPreference = 'Stop' et verifier $LASTEXITCODE)
  -Output      dossier de sortie, vu dans C:\sortie : journal (fury-journal.txt) et code (fury-code.txt)
  -Network     laisser le reseau actif (coupe par defaut)
  -DryRun      ecrire la configuration sans lancer le Bac a sable

Codes de sortie : 0 essai reussi, 1 essai en echec, 2 entree invalide ou Bac a sable absent,
3 un Bac a sable est deja ouvert, 4 delai depasse.
#>
param(
    [Parameter(Mandatory = $true)][string]$Package,
    [Parameter(Mandatory = $true)][string]$TestScript,
    [Parameter(Mandatory = $true)][string]$Output,
    [switch]$Network,
    [switch]$DryRun,
    [ValidateRange(1, 180)][int]$TimeoutMinutes = 30,
    [ValidateRange(2048, 16384)][int]$MemoryMB = 4096
)

$ErrorActionPreference = 'Stop'

function Stop-Invalid([string]$Message) {
    Write-Output $Message
    exit 2
}

function Get-Sandbox {
    @(Get-Process -Name 'WindowsSandbox*' -ErrorAction SilentlyContinue)
}

if (-not (Test-Path -LiteralPath $Package -PathType Container)) { Stop-Invalid "Dossier du paquet introuvable : $Package" }
if (-not (Test-Path -LiteralPath $TestScript -PathType Leaf)) { Stop-Invalid "Script d'essai introuvable : $TestScript" }

New-Item -ItemType Directory -Force -Path $Output | Out-Null
$packagePath = (Resolve-Path -LiteralPath $Package).ProviderPath
$outputPath = (Resolve-Path -LiteralPath $Output).ProviderPath
$codeFile = Join-Path $outputPath 'fury-code.txt'
$journal = Join-Path $outputPath 'fury-journal.txt'
Remove-Item -LiteralPath $codeFile, $journal -ErrorAction SilentlyContinue
Copy-Item -LiteralPath $TestScript -Destination (Join-Path $outputPath 'fury-essai.ps1') -Force

# Lance dans le Bac a sable : journalise, ecrit le code une seule fois, puis ferme le Bac a sable.
$runner = @'
$code = 1
try {
    Set-Location C:\paquet
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\sortie\fury-essai.ps1 *>&1 |
        Out-File -FilePath C:\sortie\fury-journal.txt -Encoding utf8
    $code = $LASTEXITCODE
}
catch {
    $_ | Out-File -FilePath C:\sortie\fury-journal.txt -Encoding utf8 -Append
}
finally {
    Set-Content -Path C:\sortie\fury-code.tmp -Value $code
    Rename-Item -Path C:\sortie\fury-code.tmp -NewName fury-code.txt
    shutdown.exe /s /t 5 /f
}
'@
Set-Content -LiteralPath (Join-Path $outputPath 'fury-run.ps1') -Value $runner -Encoding ASCII

$networking = if ($Network) { 'Default' } else { 'Disable' }
$hostPackage = [System.Security.SecurityElement]::Escape($packagePath)
$hostOutput = [System.Security.SecurityElement]::Escape($outputPath)
$configuration = @"
<Configuration>
  <Networking>$networking</Networking>
  <ClipboardRedirection>Disable</ClipboardRedirection>
  <MemoryInMB>$MemoryMB</MemoryInMB>
  <MappedFolders>
    <MappedFolder>
      <HostFolder>$hostPackage</HostFolder>
      <SandboxFolder>C:\paquet</SandboxFolder>
      <ReadOnly>true</ReadOnly>
    </MappedFolder>
    <MappedFolder>
      <HostFolder>$hostOutput</HostFolder>
      <SandboxFolder>C:\sortie</SandboxFolder>
      <ReadOnly>false</ReadOnly>
    </MappedFolder>
  </MappedFolders>
  <LogonCommand>
    <Command>powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\sortie\fury-run.ps1</Command>
  </LogonCommand>
</Configuration>
"@
$wsb = Join-Path $outputPath 'fury.wsb'
[System.IO.File]::WriteAllText($wsb, $configuration, (New-Object System.Text.UTF8Encoding($false)))

if ($DryRun) {
    Write-Host "Configuration ecrite : $wsb"
    exit 0
}

$sandbox = Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
if (-not (Test-Path -LiteralPath $sandbox)) { Stop-Invalid "Bac a sable Windows absent : activer la fonctionnalite 'Bac a sable Windows'." }
if ((Get-Sandbox).Count -gt 0) {
    Write-Host 'Un Bac a sable est deja ouvert : il n''est pas a ce script, il reste ouvert.'
    exit 3
}

Start-Process -FilePath $sandbox -ArgumentList "`"$wsb`""
$deadline = (Get-Date).AddMinutes($TimeoutMinutes)
while (-not (Test-Path -LiteralPath $codeFile) -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
}
$finished = Test-Path -LiteralPath $codeFile

# Aucun Bac a sable n'etait ouvert au lancement : ceux qui restent sont le notre.
$closing = (Get-Date).AddSeconds($(if ($finished) { 60 } else { 0 }))
while ((Get-Sandbox).Count -gt 0 -and (Get-Date) -lt $closing) { Start-Sleep -Seconds 3 }
Get-Sandbox | Stop-Process -Force -ErrorAction SilentlyContinue

if (-not $finished) {
    Write-Host "Delai depasse apres $TimeoutMinutes min. Journal : $journal"
    exit 4
}
$code = (Get-Content -LiteralPath $codeFile -Raw).Trim()
Write-Host "Essai termine avec le code $code. Journal : $journal"
if ($code -eq '0') { exit 0 }
exit 1
