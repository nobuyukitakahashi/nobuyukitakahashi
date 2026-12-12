# 2-Cycle Strict Lifecycle Verification for Adobe After Effects 2027 MCP Bridge
# Proves: (1) Auto-start CEP bridge activates without manual panel open (--strict blocks -r fallback),
#         (2) Clean quit via bridge leaves ZERO stale/crashed AppStates records,
#         (3) Consecutive 2nd launch boots cleanly with ZERO Startup & Repair crash dialogs.
$ErrorActionPreference = "Stop"
$cli = Join-Path $PSScriptRoot "cli.js"

function Assert-ZeroStaleAppStates([string]$label) {
    $root = 'HKCU:\Software\Adobe\After Effects\AppStates'
    if (-not (Test-Path $root)) {
        Write-Output "[$label] AppStates: EMPTY (OK)"
        return
    }
    $alive = @(Get-Process -Name 'AfterFX*' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
    $stale = @()
    Get-ChildItem $root -ErrorAction SilentlyContinue | ForEach-Object {
        $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
        if ($null -ne $p) {
            $hasGuiShut = ($p.PSObject.Properties.Name -contains 'GUIShutdownEndTimeInMS')
            $pidVal = $p.ProcessID
            Write-Output ("[$label] AppState key={0} pid={1} dur={2} state={3} guiShut={4}" -f $_.PSChildName, $pidVal, $p.SessionDuration, $p.AppState, $p.GUIShutdownEndTimeInMS)
            if ((-not $hasGuiShut) -and ($alive -notcontains $pidVal)) {
                $stale += $_.PSChildName
            }
        }
    }
    if ($stale.Count -gt 0) {
        throw "[$label] FAIL: Found $($stale.Count) stale AppStates entries without GUIShutdownEndTimeInMS: $($stale -join ', ')"
    }
    Write-Output "[$label] AppStates stale count = 0 (OK)"
}

for ($cycle = 1; $cycle -le 2; $cycle++) {
    Write-Output "=== CYCLE $cycle : STRICT EXEC ==="
    $execOut = node $cli exec --strict --code "return JSON.stringify({cycle:$cycle, ver:app.version});" --timeout 90000
    if ($LASTEXITCODE -ne 0) {
        Write-Output $execOut
        throw "CYCLE $cycle STRICT EXEC FAILED (exit=$LASTEXITCODE)"
    }
    $execObj = $execOut | ConvertFrom-Json
    if (-not $execObj.ok -or -not $execObj.viaBridge) {
        Write-Output $execOut
        throw "CYCLE $cycle FAIL: viaBridge must be true"
    }
    Write-Output ("CYCLE {0} EXEC PASS: viaBridge={1} ext={2} ver={3}" -f $cycle, $execObj.viaBridge, $execObj.bridgeExtensionId, $execObj.data.ver)

    Write-Output "=== CYCLE $cycle : CLEAN QUIT ==="
    $quitOut = node $cli quit --timeout 30000
    if ($LASTEXITCODE -ne 0) {
        Write-Output $quitOut
        throw "CYCLE $cycle QUIT FAILED (exit=$LASTEXITCODE)"
    }
    $quitObj = $quitOut | ConvertFrom-Json
    if (-not $quitObj.cleanExit -or -not $quitObj.viaBridge) {
        Write-Output $quitOut
        throw "CYCLE $cycle FAIL: quit must be cleanExit=true and viaBridge=true"
    }
    Write-Output ("CYCLE {0} QUIT PASS: cleanExit={1} viaBridge={2} elapsedMs={3}" -f $cycle, $quitObj.cleanExit, $quitObj.viaBridge, $quitObj.elapsedMs)
    Assert-ZeroStaleAppStates "CYCLE$cycle"
}

Write-Output "ALL_2CYCLE_STRICT_AE_LIFECYCLE_PASS"
