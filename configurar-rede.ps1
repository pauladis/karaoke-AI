# Rode uma vez, como administrador. Cria o nome localhost.karaoke neste PC e libera, só para a rede local,
# a porta 80 e a descoberta do nome karaoke.local.
$ErrorActionPreference = 'Stop'
$hosts = "$env:SystemRoot\System32\drivers\etc\hosts"
$text = [IO.File]::ReadAllText($hosts)
if ($text -notmatch '(?m)^\s*127\.0\.0\.1\s+localhost\.karaoke\b') {
    $sep = if ($text -and -not $text.EndsWith("`n")) { "`r`n" } else { '' }
    [IO.File]::AppendAllText($hosts, "${sep}127.0.0.1 localhost.karaoke`r`n")
}
if (-not (Get-NetFirewallRule -Name 'KaraokeLocal' -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name 'KaraokeLocal' -DisplayName 'Karaoke (rede local)' -Direction Inbound `
        -Action Allow -Protocol TCP -LocalPort 80 -RemoteAddress LocalSubnet | Out-Null
}
if (-not (Get-NetFirewallRule -Name 'KaraokeNome' -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name 'KaraokeNome' -DisplayName 'Karaoke (nome na rede)' -Direction Inbound `
        -Action Allow -Protocol UDP -LocalPort 5353 -RemoteAddress LocalSubnet | Out-Null
}
ipconfig /flushdns | Out-Null
Write-Host 'Pronto: http://localhost.karaoke neste PC, http://karaoke.local nos outros aparelhos'
