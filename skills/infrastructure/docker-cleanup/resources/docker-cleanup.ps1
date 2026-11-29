#Requires -Version 5.1
<#
.SYNOPSIS
    Recupere l'espace disque de Docker Desktop (backend WSL 2) sous Windows.

.DESCRIPTION
    Trois actions :
      Report         lecture seule : taille du VHDX, occupation Docker, volumes orphelins classes
                     par risque (FAIBLE, MOYEN, ELEVE). Ne modifie rien.
      RemoveVolumes  supprime les volumes nommes dans -Volumes, un par un, apres avoir reverifie
                     qu'aucun conteneur (meme arrete) ne les reference. Jamais de --force.
      Compact        fstrim du disque de donnees, arret de Docker Desktop, wsl --shutdown,
                     compactage du VHDX (Optimize-VHD ou diskpart, en administrateur), redemarrage.

    Les messages sont sans accents : Windows PowerShell 5.1 lit un script UTF-8 sans BOM en ANSI.

.EXAMPLE
    ./docker-cleanup.ps1 -Action Report -Json
    ./docker-cleanup.ps1 -Action RemoveVolumes -Volumes vol1,vol2
    ./docker-cleanup.ps1 -Action Compact
#>
[CmdletBinding()]
param(
    [ValidateSet('Report', 'RemoveVolumes', 'Compact', 'CompactDisk')]
    [string]$Action = 'Report',
    [string[]]$Volumes = @(),
    [switch]$Json,
    [string]$VhdxPath,
    [string]$LogPath = (Join-Path $env:TEMP 'docker-cleanup-compact.log'),
    [switch]$NoRestart,
    [switch]$AllowNonLowRisk
)

# 'Continue' et non 'Stop' : sous PowerShell 5.1, rediriger le stderr d'une commande native
# (docker, wsl) leve une exception en mode 'Stop'. Les erreurs sont testees via $LASTEXITCODE.
$ErrorActionPreference = 'Continue'
$DataMount = '/mnt/docker-desktop-disk'
$VolumesDir = "$DataMount/data/docker/volumes"
$DbMarkers = @{
    'PG_VERSION'      = 'postgres'
    'ibdata1'         = 'mysql'
    'mysql.ibd'       = 'mysql'
    'WiredTiger'      = 'mongodb'
    'dump.rdb'        = 'redis'
    'appendonlydir'   = 'redis'
    'raft_state.json' = 'qdrant'
    '.minio.sys'      = 'minio'
}

# ---------------------------------------------------------------- utilitaires

function Write-Log([string]$Message) {
    $line = '{0:HH:mm:ss} {1}' -f (Get-Date), $Message
    # Flux d'information et non pipeline : Write-Log est appele dans des fonctions qui renvoient
    # une valeur (Wait-Until), qu'une sortie Write-Output polluerait.
    Write-Information $line -InformationAction Continue
    Add-Content -Path $LogPath -Value $line -Encoding UTF8
}

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Test-DockerUp {
    docker info --format '{{.ServerVersion}}' *> $null
    return ($LASTEXITCODE -eq 0)
}

function ConvertTo-Bytes([string]$Text) {
    if ($Text -notmatch '^\s*([\d.]+)\s*([kKMGT]?B)') { return 0 }
    $n = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture)
    switch ($Matches[2].ToUpper()) {
        'KB' { return [long]($n * 1KB) }
        'MB' { return [long]($n * 1MB) }
        'GB' { return [long]($n * 1GB) }
        'TB' { return [long]($n * 1TB) }
        default { return [long]$n }
    }
}

function Format-Size([double]$Bytes) {
    if ($Bytes -ge 1GB) { return '{0:N2} Go' -f ($Bytes / 1GB) }
    if ($Bytes -ge 1MB) { return '{0:N1} Mo' -f ($Bytes / 1MB) }
    return '{0:N0} Ko' -f ($Bytes / 1KB)
}

function Invoke-DockerDesktopShell([string]$Script) {
    # Script passe en base64 : aucun probleme de guillemets ni de fins de ligne CRLF.
    $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Script.Replace("`r", '')))
    $out = wsl.exe -d docker-desktop sh -c "echo $b64 | base64 -d | sh" 2>$null
    return @{ Code = $LASTEXITCODE; Lines = @($out) }
}

function Find-Vhdx {
    if ($VhdxPath) { return $VhdxPath }
    $roots = @()
    $settings = Join-Path $env:APPDATA 'Docker\settings-store.json'
    if (Test-Path $settings) {
        $custom = (Get-Content $settings -Raw | ConvertFrom-Json).CustomWslDistroDir
        if ($custom) { $roots += $custom }
    }
    $roots += (Join-Path $env:LOCALAPPDATA 'Docker\wsl')
    foreach ($r in $roots) {
        foreach ($rel in 'disk\docker_data.vhdx', 'data\ext4.vhdx') {
            $p = Join-Path $r $rel
            if (Test-Path $p) { return $p }
        }
    }
    return $null
}

# ---------------------------------------------------------------- rapport

function Get-VolumeProbe {
    # Lecture seule depuis la distro docker-desktop : taille, nombre d'entrees, marqueurs de donnees.
    $script = @"
cd $VolumesDir 2>/dev/null || exit 3
for d in */; do
  n=`${d%/}; p="`$n/_data"; [ -d "`$p" ] || continue
  kb=`$(du -sk "`$p" 2>/dev/null | cut -f1)
  cnt=`$(ls -A "`$p" 2>/dev/null | wc -l)
  m=`$(find "`$p" -maxdepth 3 \( -name PG_VERSION -o -name ibdata1 -o -name mysql.ibd \
    -o -name WiredTiger -o -name dump.rdb -o -name appendonlydir -o -name raft_state.json \
    -o -name .minio.sys -o -name '*.sqlite' -o -name '*.sqlite3' -o -name '*.db' -o -name manifests \) \
    2>/dev/null | sed 's#.*/##' | sort -u | tr '\n' ',')
  echo "`$n|`$kb|`$cnt|`$m"
done
"@
    $res = Invoke-DockerDesktopShell $script
    $probe = @{}
    if ($res.Code -ne 0) { return $probe }
    foreach ($l in $res.Lines) {
        $parts = "$l".Split('|')
        if ($parts.Count -lt 4) { continue }
        $probe[$parts[0]] = @{
            Bytes   = [long]$parts[1] * 1KB
            Entries = [int]$parts[2]
            Markers = @($parts[3].Split(',') | Where-Object { $_ })
        }
    }
    return $probe
}

function Get-VolumeRisk($Vol, $Probe, $NowUtc) {
    $name = $Vol.Name
    $labeled = $Vol.Labels -and ($Vol.Labels.PSObject.Properties.Name -contains 'com.docker.volume.anonymous')
    $anonymous = $labeled -or ($name -match '^[0-9a-f]{64}$')
    $ageHours = ($NowUtc - ([datetime]$Vol.CreatedAt).ToUniversalTime()).TotalHours
    $p = $Probe[$name]

    if (-not $p) {
        $risk = if ($anonymous) { 'MOYEN' } else { 'ELEVE' }
        $reason = 'contenu non lisible : risque non evaluable'
        return @{ Risk = $risk; Reason = $reason; Anonymous = $anonymous; Bytes = $null; Markers = @() }
    }

    $db = Get-DbKinds $p.Markers
    $rule = Select-RiskRule $name $anonymous $ageHours $p $db
    return @{ Risk = $rule.Risk; Reason = $rule.Reason; Anonymous = $anonymous; Bytes = $p.Bytes; Markers = $db }
}

function Get-DbKinds($Markers) {
    return @($Markers | ForEach-Object {
            if ($DbMarkers.ContainsKey($_)) { $DbMarkers[$_] }
            elseif ($_ -match '\.(sqlite3?|db)$') { 'sqlite' }
        } | Sort-Object -Unique)
}

function Select-RiskRule($Name, $Anonymous, $AgeHours, $Probe, $Db) {
    # Grille de SKILL.md, dans l'ordre : la premiere regle vraie l'emporte.
    $rules = @(
        @{ When = { $Probe.Entries -eq 0 }; Risk = 'FAIBLE'; Reason = 'vide' }
        @{ When = { $Db.Count -gt 0 }; Risk = 'ELEVE'; Reason = 'base de donnees detectee : ' + ($Db -join ', ') }
        # Regles de nom reservees aux volumes nommes : un nom anonyme (64 caracteres hexadecimaux)
        # contient souvent 'db' par hasard.
        @{ When = { -not $Anonymous -and $Name -match '(?i)(prod|backup|bak|secret|cert|key)' }
            Risk = 'ELEVE'; Reason = 'nom evoquant des donnees sensibles ou de production' }
        @{ When = { -not $Anonymous -and $Name -match '(?i)(postgres|pg|mysql|maria|mongo|redis|qdrant|elastic|db|database)' }
            Risk = 'ELEVE'; Reason = 'nom de base de donnees, sans marqueur reconnu' }
        @{ When = { $Anonymous -and $AgeHours -lt 24 }; Risk = 'MOYEN'; Reason = 'anonyme mais cree il y a moins de 24 h' }
        @{ When = { $Anonymous }; Risk = 'FAIBLE'; Reason = 'anonyme, sans marqueur de base de donnees' }
        @{ When = { $Name -match '(?i)(^|[-_])(cache|tmp|temp)([-_]|$)' }; Risk = 'FAIBLE'; Reason = 'cache regenerable' }
        @{ When = { $Probe.Markers -contains 'manifests' }; Risk = 'MOYEN'; Reason = 'modeles re-telechargeables mais volumineux' }
    )
    foreach ($r in $rules) {
        if (& $r.When) { return $r }
    }
    return @{ Risk = 'MOYEN'; Reason = 'volume nomme : donnees applicatives possibles' }
}

function Get-DockerUsage {
    $df = @(docker system df --format '{{json .}}' | ForEach-Object { $_ | ConvertFrom-Json })
    foreach ($row in $df) {
        [pscustomobject]@{ Type = $row.Type; Size = $row.Size; Reclaimable = $row.Reclaimable; Bytes = (ConvertTo-Bytes $row.Size) }
    }
}

function Get-VolumeProject($Vol) {
    if ($Vol.Labels -and $Vol.Labels.PSObject.Properties.Name -contains 'com.docker.compose.project') {
        return $Vol.Labels.'com.docker.compose.project'
    }
    return $null
}

function Get-DanglingVolumes($Probe) {
    $names = @(docker volume ls -q -f dangling=true)
    if ($names.Count -eq 0) { return @() }
    $now = (Get-Date).ToUniversalTime()
    # '{{.Labels}}' plutot qu'un gabarit avec guillemets : PowerShell 5.1 retire les guillemets
    # internes des arguments passes a une commande native.
    $activeProjects = @(docker ps -a --format '{{.Labels}}' | ForEach-Object {
            if ($_ -match '(?:^|,)com\.docker\.compose\.project=([^,]+)') { $Matches[1] }
        } | Sort-Object -Unique)

    # Sans @() : sous PowerShell 5.1, ConvertFrom-Json emet le tableau JSON comme un seul objet,
    # et @() en ferait un tableau a un element.
    $inspected = (docker volume inspect $names) -join "`n" | ConvertFrom-Json
    $vols = foreach ($v in $inspected) {
        $r = Get-VolumeRisk $v $Probe $now
        $project = Get-VolumeProject $v
        [pscustomobject]@{
            Name          = $v.Name
            Risk          = $r.Risk
            Reason        = $r.Reason
            Size          = if ($null -ne $r.Bytes) { Format-Size $r.Bytes } else { '?' }
            Bytes         = $r.Bytes
            CreatedAt     = $v.CreatedAt
            Anonymous     = $r.Anonymous
            Project       = $project
            ProjectActive = [bool]($project -and ($activeProjects -contains $project))
        }
    }
    $order = @{ 'FAIBLE' = 0; 'MOYEN' = 1; 'ELEVE' = 2 }
    return @($vols | Sort-Object @{ e = { $order[$_.Risk] } }, @{ e = { - [double]$_.Bytes } })
}

function Get-RiskSummary($Vols) {
    foreach ($level in 'FAIBLE', 'MOYEN', 'ELEVE') {
        $set = @($Vols | Where-Object Risk -eq $level)
        [pscustomobject]@{ Risk = $level; Count = $set.Count; Size = Format-Size (($set | Measure-Object -Property Bytes -Sum).Sum) }
    }
}

function Invoke-Report {
    $vhdx = Find-Vhdx
    $vhdxBytes = if ($vhdx) { (Get-Item $vhdx).Length } else { $null }

    if (-not (Test-DockerUp)) {
        throw 'Docker ne repond pas : demarrer Docker Desktop puis relancer le rapport.'
    }

    $usage = @(Get-DockerUsage)
    $usedBytes = ($usage | Measure-Object -Property Bytes -Sum).Sum
    $probe = Get-VolumeProbe
    $vols = @(Get-DanglingVolumes $probe)
    $summary = @(Get-RiskSummary $vols)

    $result = [pscustomobject]@{
        Vhdx               = $vhdx
        VhdxSize           = if ($vhdxBytes) { Format-Size $vhdxBytes } else { $null }
        DockerUsedSize     = Format-Size $usedBytes
        CompactableEstimate = if ($vhdxBytes) { Format-Size ([math]::Max([double]0, $vhdxBytes - $usedBytes)) } else { $null }
        ContentProbe       = ($probe.Count -gt 0)
        Usage              = @($usage | Select-Object Type, Size, Reclaimable)
        Summary            = @($summary)
        DanglingVolumes    = $vols
    }

    if ($Json) { $result | ConvertTo-Json -Depth 5; return }
    Show-Report $result
}

function Show-Report($Result) {
    if (-not $Result.ContentProbe) {
        Write-Warning 'Contenu des volumes illisible : classement conservateur (aucun volume en FAIBLE).'
    }
    Write-Host "VHDX           : $($Result.Vhdx)"
    Write-Host "Taille VHDX    : $($Result.VhdxSize)   occupe par Docker : $($Result.DockerUsedSize)"
    Write-Host "Gain du compactage (estimation) : $($Result.CompactableEstimate)"
    $Result.Usage | Format-Table Type, Size, Reclaimable -AutoSize | Out-Host
    $Result.Summary | Format-Table -AutoSize | Out-Host
    $Result.DanglingVolumes | Format-Table Risk, Size, Name, Reason, Project, ProjectActive -AutoSize | Out-Host
}

# ---------------------------------------------------------------- suppression

function Invoke-RemoveVolumes {
    # Avec 'powershell -File', "a,b" arrive comme une seule chaine : on la decoupe.
    $Volumes = @($Volumes | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if ($Volumes.Count -eq 0) { throw 'Aucun volume fourni (-Volumes).' }
    if (-not (Test-DockerUp)) { throw 'Docker ne repond pas.' }
    $probe = Get-VolumeProbe
    $now = (Get-Date).ToUniversalTime()
    $results = foreach ($n in $Volumes) {
        $raw = docker volume inspect $n 2>$null
        if ($LASTEXITCODE -ne 0) { [pscustomobject]@{ Name = $n; Status = 'absent' }; continue }
        $users = @(docker ps -a -q --filter "volume=$n")
        if ($users.Count -gt 0) {
            [pscustomobject]@{ Name = $n; Status = "conserve : utilise par $($users.Count) conteneur(s)" }; continue
        }
        # Le risque est recalcule ici : le script ne compte pas sur l'appelant pour filtrer.
        $vol = ($raw -join "`n" | ConvertFrom-Json)[0]
        $risk = (Get-VolumeRisk $vol $probe $now).Risk
        if ($risk -ne 'FAIBLE' -and -not $AllowNonLowRisk) {
            $status = "conserve : risque $risk (passer -AllowNonLowRisk si l'utilisateur l'a designe)"
            [pscustomobject]@{ Name = $n; Status = $status }; continue
        }
        $err = docker volume rm $n 2>&1
        if ($LASTEXITCODE -eq 0) { [pscustomobject]@{ Name = $n; Status = 'supprime' } }
        else { [pscustomobject]@{ Name = $n; Status = "echec : $err" } }
    }
    if ($Json) { @($results) | ConvertTo-Json; return }
    $results | Format-Table -AutoSize | Out-Host
}

# ---------------------------------------------------------------- compactage

function Wait-Until([scriptblock]$Condition, [int]$TimeoutSec, [string]$What) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        if (& $Condition) { return $true }
        Start-Sleep -Seconds 2
    }
    Write-Log "Delai depasse : $What"
    return $false
}

function Test-FileFree([string]$Path) {
    try { $fs = [IO.File]::Open($Path, 'Open', 'Read', 'None'); $fs.Close(); return $true } catch { return $false }
}

function Invoke-CompactDisk([string]$Path) {
    # Partie qui exige les droits administrateur : rien d'autre ici.
    if (Get-Command Optimize-VHD -ErrorAction SilentlyContinue) {
        Write-Log 'Compactage via Optimize-VHD -Mode Full'
        # -ErrorAction Stop : sinon l'echec reste non terminant et le processus eleve sort a 0.
        Optimize-VHD -Path $Path -Mode Full -ErrorAction Stop
        return
    }
    Write-Log 'Compactage via diskpart (module Hyper-V absent)'
    $dp = Join-Path $env:TEMP 'docker-cleanup-diskpart.txt'
    Set-Content -Path $dp -Encoding ASCII -Value @(
        "select vdisk file=`"$Path`"", 'attach vdisk readonly', 'compact vdisk', 'detach vdisk')
    try {
        $out = diskpart.exe /s $dp
        $out | ForEach-Object { Add-Content -Path $LogPath -Value "  $_" -Encoding UTF8 }
        if ($LASTEXITCODE -ne 0) { throw "diskpart a echoue (code $LASTEXITCODE)" }
    }
    finally {
        # Detacher a coup sur, meme si compact vdisk a echoue apres l'attache.
        Set-Content -Path $dp -Encoding ASCII -Value @("select vdisk file=`"$Path`"", 'detach vdisk noerr')
        diskpart.exe /s $dp *> $null
        Remove-Item $dp -ErrorAction SilentlyContinue
    }
}

function Start-DockerDesktop {
    docker desktop start *> $null
    if ($LASTEXITCODE -ne 0) {
        $exe = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
        if (Test-Path $exe) { Start-Process $exe }
    }
    if (Wait-Until { Test-DockerUp } 180 'redemarrage de Docker') { Write-Log 'Docker Desktop redemarre.' }
}

function Invoke-Compact {
    Set-Content -Path $LogPath -Value '' -Encoding UTF8
    $vhdx = Find-Vhdx
    if (-not $vhdx) { throw 'VHDX de Docker Desktop introuvable (passer -VhdxPath).' }
    $before = (Get-Item $vhdx).Length
    Write-Log "VHDX : $vhdx ($(Format-Size $before))"

    if (Test-DockerUp) {
        # Le disque de donnees est monte sans 'discard' : sans fstrim, les blocs liberes ne sont pas
        # rendus au VHDX et le compactage ne gagne presque rien.
        Write-Log 'fstrim du disque de donnees Docker'
        $t = wsl.exe -d docker-desktop fstrim -v $DataMount 2>&1
        Write-Log "  $t"
    }
    else {
        Write-Log 'Docker arrete : fstrim impossible, le gain peut etre faible.'
    }

    Write-Log 'Arret de Docker Desktop'
    docker desktop stop *> $null
    if ($LASTEXITCODE -ne 0) {
        Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue | Stop-Process
    }
    $stopped = { -not (Get-Process 'com.docker.backend', 'Docker Desktop' -ErrorAction SilentlyContinue) }
    Wait-Until $stopped 90 'arret de Docker Desktop' | Out-Null

    Write-Log 'wsl --shutdown (arrete toutes les distributions WSL)'
    wsl.exe --shutdown
    if (-not (Wait-Until { Test-FileFree $vhdx } 90 'liberation du VHDX')) {
        Write-Log 'Le VHDX reste verrouille : compactage annule, le disque n''a pas ete modifie.'
        if (-not $NoRestart) { Start-DockerDesktop }
        exit 2
    }

    $code = 0
    try {
        if (Test-Admin) {
            Invoke-CompactDisk $vhdx
        }
        else {
            Write-Log 'Elevation UAC demandee pour le compactage'
            $argList = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Action CompactDisk " +
                "-VhdxPath `"$vhdx`" -LogPath `"$LogPath`""
            $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
            $proc = Start-Process $ps -Verb RunAs -ArgumentList $argList -Wait -PassThru -ErrorAction Stop
            $code = $proc.ExitCode
            if ($code -ne 0) { Write-Log "Compactage eleve en echec (code $code)" }
        }
    }
    catch {
        $code = 1
        Write-Log "Compactage refuse ou en echec : $($_.Exception.Message)"
    }

    $after = (Get-Item $vhdx).Length
    $gain = [math]::Max([double]0, $before - $after)
    Write-Log ("Avant : {0}  Apres : {1}  Gain : {2}" -f (Format-Size $before), (Format-Size $after), (Format-Size $gain))

    if (-not $NoRestart) { Start-DockerDesktop }
    if ($code -ne 0) { exit $code }
}

# ---------------------------------------------------------------- point d'entree

switch ($Action) {
    'Report' { Invoke-Report }
    'RemoveVolumes' { Invoke-RemoveVolumes }
    'Compact' { Invoke-Compact }
    'CompactDisk' {
        try { Invoke-CompactDisk $VhdxPath; exit 0 }
        catch { Write-Log "Erreur : $($_.Exception.Message)"; exit 1 }
    }
}
