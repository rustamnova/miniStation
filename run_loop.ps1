while ($true) {
    & "$PSScriptRoot\run_once.ps1" @args
    Start-Sleep -Seconds 300
}
