# Medilacra — Windows single-user SSM Streamlit launcher.
# Uses the existing Windows AWS CLI, Session Manager plugin and shn-testing SSO profile.
# Does NOT install software, expose ports, start Docker, or modify EC2.
[CmdletBinding()]
param(
    [ValidateSet('open', 'status', 'close')]
    [string]$Action = 'open',
    [switch]$NoBrowser
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$AwsProfile = 'shn-testing'
$AwsRegion = 'us-east-1'
$Ec2InstanceId = 'i-09b7b758d9e24926f'
$AppPort = 18510
$HealthUrl = "http://127.0.0.1:$AppPort/_stcore/health"
$AppUrl = "http://127.0.0.1:$AppPort"
$StateDir = Join-Path $env:LOCALAPPDATA 'Medilacra'
$StateFile = Join-Path $StateDir 'streamlit-ssm.json'

function Get-ActiveTunnel {
    if (-not (Test-Path -LiteralPath $StateFile)) { return $null }
    try {
        $state = Get-Content -LiteralPath $StateFile -Raw | ConvertFrom-Json
        if ($state.target -ne $Ec2InstanceId -or [int]$state.port -ne $AppPort) { return $null }
        $p = Get-Process -Id ([int]$state.pid) -ErrorAction Stop
        if ($p.ProcessName -ine 'aws') { return $null }
        if ([long]$state.startTicks -ne [long]$p.StartTime.ToUniversalTime().Ticks) { return $null }
        # Refuse to reuse or kill a PID that no longer matches our exact SSM session.
        $cim = Get-CimInstance Win32_Process -Filter "ProcessId = $($p.Id)" -ErrorAction Stop
        if ($null -eq $cim -or $cim.CommandLine -notlike "*$Ec2InstanceId*" -or
            $cim.CommandLine -notlike '*AWS-StartPortForwardingSession*' -or
            $cim.CommandLine -notlike "*$AwsProfile*") { return $null }
        return [pscustomobject]@{ Process = $p; State = $state }
    } catch {
        return $null
    }
}

function Test-LocalPort {
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $pending = $client.BeginConnect('127.0.0.1', $AppPort, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne(600)) { return $false }
        $client.EndConnect($pending)
        return $true
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Test-AppHealth {
    try {
        $response = Invoke-WebRequest -Uri $HealthUrl -UseBasicParsing -TimeoutSec 2
        return ($response.StatusCode -eq 200 -and $response.Content.Trim() -eq 'ok')
    } catch {
        return $false
    }
}

function Test-Administrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Require-WindowsAws {
    foreach ($program in @('aws.exe', 'session-manager-plugin.exe')) {
        if (-not (Get-Command $program -ErrorAction SilentlyContinue)) {
            throw "$program was not found in Windows PATH. Install AWS CLI and Session Manager plugin, then restart Windows PowerShell."
        }
    }
}

function Require-SSO {
    & aws.exe sts get-caller-identity --profile $AwsProfile --region $AwsRegion --output json 1>$null 2>$null
    if ($LASTEXITCODE -eq 0) { return }
    Write-Host "Windows AWS SSO login is required for profile '$AwsProfile'." -ForegroundColor Yellow
    & aws.exe sso login --profile $AwsProfile
    if ($LASTEXITCODE -ne 0) { throw 'SSO login failed. Verify the Windows profile and permitted account/role.' }
    & aws.exe sts get-caller-identity --profile $AwsProfile --region $AwsRegion --output json 1>$null 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Windows AWS authorization check failed after SSO login.' }
}

function End-Tunnel($active) {
    if ($null -eq $active) { return }
    # taskkill /T includes the session-manager-plugin subprocess spawned by aws.exe.
    # Call only after validating PID, process start time, command line and EC2 target.
    & taskkill.exe /PID $active.Process.Id /T /F 1>$null 2>$null
}

try {
    if ($Action -eq 'status') {
        $active = Get-ActiveTunnel
        if ($null -ne $active) {
            Write-Host "Managed SSM tunnel process: $($active.Process.Id)" -ForegroundColor Green
            if (-not (Test-LocalPort)) {
                Write-Warning "AWS process exists, but Windows port $AppPort is NOT LISTENING. SSM forwarding was not established. Inspect AWS output directly from ordinary Windows PowerShell; this is not an application health check."
            } elseif (Test-AppHealth) {
                Write-Host "Medilacra responding: $AppUrl" -ForegroundColor Green
            } else {
                Write-Warning "Local port $AppPort is listening, but Streamlit health is failing. Check target port and EC2 app health."
            }
        } else {
            Write-Host 'No managed Medilacra SSM tunnel is running.' -ForegroundColor Yellow
            if (Test-LocalPort) {
                Write-Warning "Port $AppPort is occupied by another or untracked process; will not take it over."
            }
        }
        exit 0
    }

    if ($Action -eq 'close') {
        $active = Get-ActiveTunnel
        if ($null -eq $active) {
            Write-Host 'No managed tunnel to close. Docker on EC2 is not affected.'
            if (Test-LocalPort) { Write-Warning "Local port $AppPort remains occupied by another process." }
        } else {
            End-Tunnel $active
            Write-Host 'Closed the managed local SSM tunnel. EC2 and Docker are unaffected.' -ForegroundColor Green
        }
        if (Test-Path -LiteralPath $StateFile) { Remove-Item -LiteralPath $StateFile -Force }
        exit 0
    }

    # Action=open. Never require elevation for a user-scoped SSO profile.
    # If Windows Smart App Control blocks the downloaded launcher, it needs an
    # approved signed/trusted distribution; running as Administrator is not a fix.
    if (Test-Administrator) {
        throw "Do not run as Administrator. The Windows shn-testing SSO profile belongs to your ordinary user session. Use a normal PowerShell window; ask IT for a signed/approved launcher if Windows app protection blocks the file."
    }

    # Action=open. Reuse only a tunnel this launcher can verify belongs to us.
    $active = Get-ActiveTunnel
    if ($null -ne $active) {
        if (-not (Test-AppHealth)) {
            if (-not (Test-LocalPort)) {
                throw "AWS launcher process $($active.Process.Id) is running, but Windows port $AppPort is NOT LISTENING. SSM failed before forwarding. Close the stale launcher with 'close', then run the documented AWS CLI command in normal PowerShell to see the actual error."
            }
            throw "Windows port $AppPort is listening, but $HealthUrl is not healthy. Check the EC2 Streamlit container and port-forward target."
        }
        Write-Host 'Existing managed Medilacra tunnel is healthy.' -ForegroundColor Green
        if (-not $NoBrowser) { Start-Process $AppUrl }
        exit 0
    }
    if (Test-LocalPort) {
        throw "Local port $AppPort is already in use by an untracked process. Stop the old SSM tunnel before using this launcher."
    }

    Require-WindowsAws
    Require-SSO

    if (-not (Test-Path -LiteralPath $StateDir)) {
        New-Item -Path $StateDir -ItemType Directory -Force | Out-Null
    }
    $command = Get-Command 'aws.exe' -ErrorAction Stop
    # Until a real Windows desktop end-to-end smoke test passes, keep the SSM
    # console visible so IAM/CLI/plugin failures are not silently hidden.
    # When working, the operator can minimize that window; closing it ends the tunnel.
    # Values intentionally contain no spaces, avoiding Windows argument quoting issues.
    $ssmArgs = @(
        'ssm', 'start-session',
        '--target', $Ec2InstanceId,
        '--document-name', 'AWS-StartPortForwardingSession',
        '--parameters', "portNumber=$AppPort,localPortNumber=$AppPort",
        '--profile', $AwsProfile,
        '--region', $AwsRegion
    )
    Write-Host "Starting Windows AWS SSM to EC2 $Ec2InstanceId; local port $AppPort..."
    Write-Host "The separate AWS window is deliberately VISIBLE for diagnostics. Do not close it if the tunnel works." -ForegroundColor Yellow
    $process = Start-Process -FilePath $command.Source -ArgumentList $ssmArgs -WindowStyle Normal -PassThru
    $state = @{
        schema_version = '1.0'
        pid = $process.Id
        startTicks = $process.StartTime.ToUniversalTime().Ticks
        target = $Ec2InstanceId
        port = $AppPort
        profile = $AwsProfile
        region = $AwsRegion
        created_utc = [DateTime]::UtcNow.ToString('o')
    }
    $state | ConvertTo-Json | Set-Content -LiteralPath $StateFile -Encoding UTF8

    $healthy = $false
    $everListening = $false
    for ($i = 0; $i -lt 45; $i++) {
        $process.Refresh()
        if ($process.HasExited) {
            Write-Warning "AWS CLI exited with code $($process.ExitCode) before a healthy Streamlit response. Read the AWS window's error output."
            break
        }
        if (Test-LocalPort) {
            $everListening = $true
            if (Test-AppHealth) { $healthy = $true; break }
        }
        if ($i % 5 -eq 0) {
            if ($everListening) { Write-Host "SSM local port is listening; waiting for Streamlit health ($i seconds)..." }
            else { Write-Host "Waiting for SSM port $AppPort to listen ($i seconds)..." }
        }
        Start-Sleep -Seconds 1
    }
    if (-not $healthy) {
        $active = Get-ActiveTunnel
        if ($null -ne $active) { End-Tunnel $active }
        Remove-Item -LiteralPath $StateFile -Force -ErrorAction SilentlyContinue
        if (-not $everListening) {
            throw "AWS process started but port $AppPort NEVER LISTENED. Check the visible AWS window for IAM denial, argument/SSM plugin errors, or an expired/incorrect Windows SSO profile. No EC2 changes were made."
        }
        throw "SSM port $AppPort listened, but Streamlit did not return HTTP 200 'ok'. Check the EC2 container's health before any restart. No EC2 changes were made."
    }

    Write-Host "Medilacra is healthy: $AppUrl" -ForegroundColor Green
    if (-not $NoBrowser) { Start-Process $AppUrl }
    Write-Host 'The tunnel remains in the separate AWS console (you can minimize it). Closing that window stops browser access, not EC2 Docker.'
    exit 0
} catch {
    Write-Error $_.Exception.Message
    exit 1
}
