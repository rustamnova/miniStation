$TaskName = "GeekMagic Crypto Screen"
schtasks.exe /Delete /TN $TaskName /F | Out-Host
