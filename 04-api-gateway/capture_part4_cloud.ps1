$ErrorActionPreference = 'Stop'

$base = 'https://phamlechuan-2a202603784-production.up.railway.app'
$secureKey = Read-Host 'Nhap AGENT_API_KEY cua Railway (ky tu se duoc an)' -AsSecureString
$apiKey = [System.Net.NetworkCredential]::new('', $secureKey).Password

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$reportsDir = Join-Path $repoRoot 'reports'
$logPath = Join-Path $reportsDir 'part4-curl-output.txt'
$bodyFile = Join-Path $env:TEMP 'day14-part4-ask.json'
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

New-Item -ItemType Directory -Force -Path $reportsDir | Out-Null
[System.IO.File]::WriteAllText($bodyFile, '{"question":"Hello"}', $utf8NoBom)
if (Test-Path -LiteralPath $logPath) { Remove-Item -LiteralPath $logPath }

Write-Host 'Cho rate limit cu het han (65 giay) truoc khi do...'
Start-Sleep -Seconds 65
Start-Transcript -Path $logPath | Out-Null

try {
    Write-Host '=== 401: POST /ask without API key ==='
    $response = & curl.exe -sS -i -X POST "$base/ask" `
        -H 'Content-Type: application/json' `
        --data-binary "@$bodyFile"
    $response

    Write-Host '=== 200: POST /ask with valid API key ==='
    $response = & curl.exe -sS -i -X POST "$base/ask" `
        -H "X-API-Key: $apiKey" `
        -H 'Content-Type: application/json' `
        --data-binary "@$bodyFile"
    $response

    Write-Host '=== Repeat valid requests until rate limit returns 429 ==='
    for ($i = 1; $i -le 15; $i++) {
        Write-Host "Request $i"
        $response = & curl.exe -sS -i -X POST "$base/ask" `
            -H "X-API-Key: $apiKey" `
            -H 'Content-Type: application/json' `
            --data-binary "@$bodyFile"
        $response
        if (($response -join "`n") -match 'HTTP/\S+\s+429') { break }
    }
}
finally {
    Stop-Transcript | Out-Null
}

Write-Host "Da luu output (khong co gia tri API key) tai: $logPath"
