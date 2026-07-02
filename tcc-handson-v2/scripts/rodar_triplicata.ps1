# =============================================================================
# Script de execucao automatizada da triplicata - v2
# TCC - Gabriel Gusmao Santino
#
# Coleta CPU e memoria via 'docker stats' (compativel com Docker Desktop/WSL2)
# =============================================================================
# Uso: navegar ate a pasta da arquitetura desejada e rodar:
#   ..\scripts\rodar_triplicata.ps1 -Arquitetura "monolito-vertical"
# =============================================================================

param(
    [Parameter(Mandatory=$true)]
    [string]$Arquitetura
)

$ErrorActionPreference = "Stop"

$RAIZ = Resolve-Path "$PSScriptRoot\.."
$DIR_ARCH = Join-Path $RAIZ $Arquitetura
$DIR_K6 = Join-Path $DIR_ARCH "k6"
$DIR_RESULTADOS = Join-Path $RAIZ "resultados"

if (-not (Test-Path $DIR_RESULTADOS)) {
    New-Item -ItemType Directory -Path $DIR_RESULTADOS | Out-Null
}

$prefixos = @{
    "monolito-vertical"   = "mv"
    "monolito-horizontal" = "mh"
    "microservicos"       = "ms"
}
$prefixo = $prefixos[$Arquitetura]

if (-not $prefixo) {
    Write-Host "ERRO: arquitetura desconhecida '$Arquitetura'" -ForegroundColor Red
    exit 1
}

$perfis = @("bancario", "telecom", "ecommerce")
$repeticoes = 3

Write-Host ""
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host " TRIPLICATA - $Arquitetura" -ForegroundColor Cyan
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host ""

# Verificar app
$tentativas = 0
$appOk = $false
while ($tentativas -lt 10 -and -not $appOk) {
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 3
        $appOk = $true
    } catch {
        $tentativas++
        Write-Host "  Aguardando aplicacao subir... ($tentativas/10)" -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    }
}

if (-not $appOk) {
    Write-Host "[ERRO] Aplicacao nao respondeu na porta 8000 apos 50s." -ForegroundColor Red
    exit 1
}
Write-Host "[OK] Aplicacao respondendo na porta 8000" -ForegroundColor Green
Write-Host ""

# ---------------------------------------------------------------------------
# Funcao: coletar docker stats em background durante o teste
# ---------------------------------------------------------------------------
function Start-DockerStatsCollection {
    param([string]$OutputFile, [int]$IntervalSec = 5)

    $scriptBlock = {
        param($outFile, $interval)
        "timestamp,container_name,cpu_pct,mem_usage_mb,mem_limit_mb,mem_pct" | Out-File -FilePath $outFile -Encoding utf8

        while ($true) {
            $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
            $stats = docker stats --no-stream --format "{{.Name}},{{.CPUPerc}},{{.MemUsage}},{{.MemPerc}}" 2>$null

            foreach ($line in $stats) {
                if (-not $line) { continue }
                $parts = $line -split ","
                if ($parts.Count -lt 4) { continue }

                $name = $parts[0]

                # Filtrar containers da aplicacao
                $isApp = ($name -match "app" -or $name -match "pedidos" -or $name -match "pagamentos" -or $name -match "notificacoes")
                if (-not $isApp) { continue }

                $cpu = ($parts[1] -replace '%','').Trim()

                $memParts = $parts[2] -split "/"
                $memUsage = 0; $memLimit = 0
                if ($memParts.Count -eq 2) {
                    $rawU = $memParts[0].Trim()
                    $rawL = $memParts[1].Trim()
                    if ($rawU -match '([\d.]+)GiB') { $memUsage = [double]$Matches[1] * 1024 }
                    elseif ($rawU -match '([\d.]+)MiB') { $memUsage = [double]$Matches[1] }
                    elseif ($rawU -match '([\d.]+)KiB') { $memUsage = [double]$Matches[1] / 1024 }
                    if ($rawL -match '([\d.]+)GiB') { $memLimit = [double]$Matches[1] * 1024 }
                    elseif ($rawL -match '([\d.]+)MiB') { $memLimit = [double]$Matches[1] }
                }

                $memPct = ($parts[3] -replace '%','').Trim()

                "$ts,$name,$cpu,$([math]::Round($memUsage,1)),$([math]::Round($memLimit,1)),$memPct" | Out-File -FilePath $outFile -Append -Encoding utf8
            }
            Start-Sleep -Seconds $interval
        }
    }

    $job = Start-Job -ScriptBlock $scriptBlock -ArgumentList $OutputFile, $IntervalSec
    return $job
}

# ---------------------------------------------------------------------------
# Execucao
# ---------------------------------------------------------------------------
foreach ($perfil in $perfis) {
    Write-Host "--------------------------------------------------------------------------" -ForegroundColor White
    Write-Host " Perfil: $perfil" -ForegroundColor White
    Write-Host "--------------------------------------------------------------------------" -ForegroundColor White

    for ($rep = 1; $rep -le $repeticoes; $rep++) {
        $tag = "$prefixo`_$perfil`_r$rep"
        $arquivoK6 = Join-Path $DIR_RESULTADOS "$tag.json"
        $arquivoSummary = Join-Path $DIR_RESULTADOS "$tag`_summary.json"
        $arquivoStats = Join-Path $DIR_RESULTADOS "$tag`_docker_stats.csv"
        $script = Join-Path $DIR_K6 "$perfil.js"

        Write-Host ""
        Write-Host "  Execucao $rep/$repeticoes - $tag" -ForegroundColor Cyan

        # Iniciar coleta docker stats em background
        $statsJob = Start-DockerStatsCollection -OutputFile $arquivoStats -IntervalSec 5
        Write-Host "    coleta de CPU/memoria iniciada" -ForegroundColor Gray

        # Rodar k6
        $inicio = Get-Date
        $stderr_log = Join-Path $env:TEMP "k6_stderr.log"
        $proc = Start-Process -FilePath "k6" `
            -ArgumentList "run", "--out", "json=$arquivoK6", "--summary-export=$arquivoSummary", $script `
            -NoNewWindow -Wait -PassThru -RedirectStandardError $stderr_log

        $fim = Get-Date
        $duracao = [math]::Round(($fim - $inicio).TotalSeconds)

        # Parar coleta
        Stop-Job $statsJob -ErrorAction SilentlyContinue
        Remove-Job $statsJob -Force -ErrorAction SilentlyContinue

        if ($proc.ExitCode -ne 0) {
            Write-Host "    [aviso] k6 exit code $($proc.ExitCode)" -ForegroundColor Yellow
        }

        $statsLinhas = 0
        if (Test-Path $arquivoStats) {
            $statsLinhas = (Get-Content $arquivoStats | Measure-Object).Count - 1
        }

        Write-Host "    duracao: ${duracao}s | stats: $statsLinhas pontos" -ForegroundColor Gray
        Write-Host "    [OK] $tag completo" -ForegroundColor Green

        if ($rep -lt $repeticoes) {
            Write-Host "    aguardando 20s..." -ForegroundColor Gray
            Start-Sleep -Seconds 20
        }
    }
    Write-Host ""
}

Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host " TRIPLICATA $Arquitetura CONCLUIDA" -ForegroundColor Green
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host " Arquivos em: $DIR_RESULTADOS" -ForegroundColor White
Write-Host ""
