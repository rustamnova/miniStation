function Invoke-Python {
    param(
        [string[]]$Arguments
    )

    $CodexPython = "C:\Users\RustamNova\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    if (Test-Path $CodexPython) {
        & $CodexPython @Arguments
        return
    }

    $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($PyLauncher) {
        & $PyLauncher.Source -3 @Arguments
        return
    }

    $Python = Get-Command python -ErrorAction SilentlyContinue
    if ($Python) {
        & $Python.Source @Arguments
        return
    }

    throw "Python 3 was not found. Install Python 3.11+ and run: py -3 -m pip install -r requirements.txt"
}

 $ScriptArgs = @(
    "$PSScriptRoot\btc_screen.py",
    "--once",
    "--mode", "album",
    "--output", "$PSScriptRoot\btc.jpg",
    "--output-dir", "$PSScriptRoot\cards"
) + $args

Invoke-Python -Arguments $ScriptArgs
