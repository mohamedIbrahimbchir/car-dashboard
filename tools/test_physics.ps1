# Tests Physics.vi through LabVIEW ActiveX.
# Calls the VI repeatedly (one call = one 100 ms Update), feeding "Car State out" back into
# "Car State in", and compares every step with a reference model of the physics in CLAUDE.md.
# Usage (LabVIEW 2020 open):  powershell -ExecutionPolicy Bypass -File tools\test_physics.ps1

$ErrorActionPreference = 'Stop'
$viPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'Physics.vi'

# Car State cluster order: 0 ignition, 1 gear, 2 acc, 3 brake, 4 blinker, 5 speed, 6 rpm,
# 7 fuel, 8 temp, 9 odo, 10 blink_phase, 11 warnings(low_fuel, overheat, overspeed)
function New-State {
    param([bool]$ign, [int]$gear, [bool]$acc, [bool]$brake,
          [double]$speed, [double]$rpm, [double]$fuel, [double]$temp, [double]$odo)
    [object[]]@($ign, [int]$gear, $acc, $brake, [int]0, $speed, $rpm, $fuel, $temp, $odo, $false,
                [object[]]@($false, $false, $false))
}

# Reference model (same formulas as CLAUDE.md; brake wins over acc)
$ratios = 3.5, 2.1, 1.4, 1.0, 0.8
function Step-Model($s) {
    $ign = [bool]$s[0]; $gear = [int]$s[1]; $acc = [bool]$s[2]; $brake = [bool]$s[3]
    $speed = [double]$s[5]; $fuel = [double]$s[7]; $temp = [double]$s[8]; $odo = [double]$s[9]
    $on = $ign -and ($fuel -gt 0)
    $r = if ($gear -ge 1 -and $gear -le 5) { $ratios[$gear - 1] } else { 0.0 }
    $vmax = if ($r -gt 0) { 6200 / ($r * 30) } else { 0.0 }
    if ($brake)                                { $v = $speed - 4 }
    elseif ($acc -and $on -and $gear -ge 1)    { $v = [Math]::Min($speed + 2, $vmax) }
    else                                       { $v = $speed - 0.3 }
    $v = [Math]::Max($v, 0)
    if (-not $on)       { $rpm = 0.0 }
    elseif ($gear -eq 0) { $rpm = if ($acc) { 4000.0 } else { 800.0 } }
    else                { $rpm = 800 + $v * $r * 30 }
    $fuel2 = [Math]::Max($fuel - $rpm * 5e-6, 0)
    $target = if ($on) { 90 + ($rpm - 3000) / 200 } else { 20.0 }
    $temp2 = $temp + ($target - $temp) * 0.01
    $odo2 = $odo + $v / 36000
    New-State $ign $gear $acc $brake $v $rpm $fuel2 $temp2 $odo2
}

# PowerShell's COM adapter fails on LabVIEW 2020 objects, so call IDispatch through reflection.
$ComT = [System.__ComObject]; $BF = [Reflection.BindingFlags]
# PowerShell wraps values in PSObject, which COM rejects; rebuild plain object[] recursively.
function ConvertTo-Plain($x) {
    if ($x -is [System.Management.Automation.PSObject]) { $x = $x.psobject.BaseObject }
    if ($x -is [array]) {
        $n = New-Object 'object[]' $x.Count
        for ($i = 0; $i -lt $x.Count; $i++) { $n[$i] = ConvertTo-Plain $x[$i] }
        return ,$n
    }
    return $x
}
function Invoke-Com($obj, $method, [object[]]$argList) {
    $plain = ConvertTo-Plain $argList
    $ComT.InvokeMember($method, $BF::InvokeMethod, $null, $obj, $plain)
}

$lv = New-Object -ComObject LabVIEW.Application
$vi = Invoke-Com $lv 'GetVIReference' @($viPath, '', $false, 0)

$fields = @{ speed = 5; rpm = 6; fuel = 7; temp = 8; odo = 9 }
$fail = 0

function Invoke-Scenario($name, $ign, $gear, $acc, $brake, $steps) {
    # Continues from the current state, changes only the driver inputs
    $script:lvState[0] = $ign;  $script:lvState[1] = [int]$gear
    $script:lvState[2] = $acc;  $script:lvState[3] = $brake
    $script:refState[0] = $ign; $script:refState[1] = [int]$gear
    $script:refState[2] = $acc; $script:refState[3] = $brake
    $bad = 0
    for ($i = 1; $i -le $steps; $i++) {
        Invoke-Com $vi 'SetControlValue' @('Car State in', [object[]]$script:lvState)
        Invoke-Com $vi 'Run' @($false)
        $script:lvState = [object[]](Invoke-Com $vi 'GetControlValue' @('Car State out'))
        $script:refState = Step-Model $script:refState
        foreach ($f in $fields.Keys) {
            $a = [double]$script:lvState[$fields[$f]]; $e = [double]$script:refState[$fields[$f]]
            if ([Math]::Abs($a - $e) -gt 1e-6) {
                if ($bad -lt 5) { Write-Host ("  step {0}: {1} = {2:N4}, expected {3:N4}" -f $i, $f, $a, $e) -ForegroundColor Red }
                $bad++
            }
        }
    }
    $s = $script:lvState
    $msg = "{0,-34} speed {1,7:N2}  rpm {2,7:N0}  fuel {3,7:N4}  temp {4,6:N2}  odo {5,8:N5}" -f `
        $name, [double]$s[5], [double]$s[6], [double]$s[7], [double]$s[8], [double]$s[9]
    if ($bad -eq 0) { Write-Host "PASS  $msg" -ForegroundColor Green }
    else { Write-Host "FAIL  $msg  ($bad mismatches)" -ForegroundColor Red; $script:fail++ }
}

$script:lvState  = New-State $false 1 $false $false 0 0 50 20 0
$script:refState = New-State $false 1 $false $false 0 0 50 20 0

Invoke-Scenario 'ignition off, acc (no effect)'     $false 1 $true  $false 10
Invoke-Scenario 'gear 1, acc 4 s (vmax 59.05)'      $true  1 $true  $false 40
Invoke-Scenario 'gear 3, acc 6 s'                   $true  3 $true  $false 60
Invoke-Scenario 'coast 2 s'                         $true  3 $false $false 20
Invoke-Scenario 'neutral, acc (rpm 4000, coasting)' $true  0 $true  $false 10
Invoke-Scenario 'gear 5, acc 10 s'                  $true  5 $true  $false 100
Invoke-Scenario 'acc + brake (brake wins)'          $true  5 $true  $true  5
Invoke-Scenario 'brake to stop'                     $true  5 $false $true  60
Invoke-Scenario 'idle 3 s'                          $true  1 $false $false 30

# Empty tank: engine must stop
$script:lvState[7] = 0.0005; $script:refState[7] = 0.0005
Invoke-Scenario 'fuel runs out'                     $true  1 $true  $false 20

if ($fail -eq 0) { Write-Host "`nAll scenarios match CLAUDE.md physics." -ForegroundColor Green; exit 0 }
else { Write-Host "`n$fail scenario(s) failed." -ForegroundColor Red; exit 1 }
