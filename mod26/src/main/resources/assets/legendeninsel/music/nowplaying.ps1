# Liest die laufende Wiedergabe von Windows (Spotify, YouTube im Browser, Musik-App ...) und fuehrt Befehle aus.
# Gibt alle ~1,5 Sekunden eine JSON-Zeile aus. Befehle (toggle/next/prev) kommen ueber die Datei in $env:LI_MUSIC_CMD.
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, $type) {
    $t = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
    $null = $t.Wait(4000)
    if ($t.IsCompleted) { $t.Result } else { $null }
}
$null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime]
$null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties, Windows.Media.Control, ContentType = WindowsRuntime]
$mgrType = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]
$propType = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties]
$mgr = Await ($mgrType::RequestAsync()) $mgrType
$cmdFile = $env:LI_MUSIC_CMD

function Pick-Session {
    $first = $null
    foreach ($s in $mgr.GetSessions()) {
        if ([string]$s.GetPlaybackInfo().PlaybackStatus -eq 'Playing') { return $s }
        if (-not $first) { $first = $s }
    }
    if ($first) { return $first }
    return $mgr.GetCurrentSession()
}

$n = 0
while ($true) {
    try {
        if ($cmdFile -and (Test-Path $cmdFile)) {
            $c = ([string](Get-Content $cmdFile -Raw)).Trim()
            Remove-Item $cmdFile -Force
            $s = Pick-Session
            if ($s) {
                if ($c -eq 'toggle') { $null = Await ($s.TryTogglePlayPauseAsync()) ([bool]) }
                elseif ($c -eq 'next') { $null = Await ($s.TrySkipNextAsync()) ([bool]) }
                elseif ($c -eq 'prev') { $null = Await ($s.TrySkipPreviousAsync()) ([bool]) }
            }
            $n = 0
        }
        if ($n -le 0) {
            $o = [ordered]@{ t = ''; a = ''; app = ''; playing = $false; pos = 0; len = 0 }
            $s = Pick-Session
            if ($s) {
                $p = Await ($s.TryGetMediaPropertiesAsync()) $propType
                if ($p) { $o.t = [string]$p.Title; $o.a = [string]$p.Artist }
                $o.app = [string]$s.SourceAppUserModelId
                $o.playing = ([string]$s.GetPlaybackInfo().PlaybackStatus -eq 'Playing')
                $tl = $s.GetTimelineProperties()
                if ($tl) {
                    $o.pos = [math]::Round($tl.Position.TotalSeconds, 1)
                    $o.len = [math]::Round($tl.EndTime.TotalSeconds - $tl.StartTime.TotalSeconds, 1)
                }
            }
            [Console]::Out.WriteLine(($o | ConvertTo-Json -Compress))
            [Console]::Out.Flush()
            $n = 4
        }
        $n--
    } catch { }
    Start-Sleep -Milliseconds 300
}
