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
            if (Test-AppHealth) { Write-Host "Medilacra responding: $AppUrl" -ForegroundColor Green }
            else { Write-Warning 'The managed SSM process exists, but Medilacra is not answering its health endpoint.' }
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

    # Action=open. Reuse only a tunnel this launcher can verify belongs to us.
    $active = Get-ActiveTunnel
    if ($null -ne $active) {
        if (-not (Test-AppHealth)) {
            throw "The managed tunnel exists, but $HealthUrl is not healthy. Run Status-Medilacra.cmd; check the EC2 container if necessary."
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
    # AWS CLI/Session Manager are launched in their own MINIMIZED Windows console;
    # that process keeps the forwarding session alive independently of this script.
    # Values intentionally contain no spaces, avoiding Windows argument quoting issues.
    $ssmArgs = @(
        'ssm', 'start-session',
        '--target', $Ec2InstanceId,
        '--document-name', 'AWS-StartPortForwardingSession',
        '--parameters', "portNumber=$AppPort,localPortNumber=$AppPort",
        '--profile', $AwsProfile,
        '--region', $AwsRegion
    )
    Write-Host "Connecting through SSM to Medilacra EC2 $Ec2InstanceId on port $AppPort..."
    $process = Start-Process -FilePath $command.Source -ArgumentList $ssmArgs -WindowStyle Minimized -PassThru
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
    for ($i = 0; $i -lt 45; $i++) {
        if ($process.HasExited) { break }
        if (Test-AppHealth) { $healthy = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $healthy) {
        $active = Get-ActiveTunnel
        if ($null -ne $active) { End-Tunnel $active }
        Remove-Item -LiteralPath $StateFile -Force -ErrorAction SilentlyContinue
        throw 'SSM tunnel started but Medilacra did not become healthy. The tunnel was closed; check Windows SSO, IAM/SSM and the EC2 container health. No EC2 changes were made.'
    }

    Write-Host "Medilacra is healthy: $AppUrl" -ForegroundColor Green
    if (-not $NoBrowser) { Start-Process $AppUrl }
    Write-Host 'The SSM tunnel runs in a minimized console; use Close-Medilacra-Tunnel.cmd to stop it.'
    exit 0
} catch {
    Write-Error $_.Exception.Message
    exit 1
}
