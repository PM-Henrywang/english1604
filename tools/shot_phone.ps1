# 用手机尺寸（390×844，2 倍像素）截一张真实布局的图
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8765"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$out = "E:\dsh-workspace\english1604\shots\app_phone.png"

$profile = Join-Path $env:TEMP ("edge_phone_" + [guid]::NewGuid().ToString("N"))
$proc = Start-Process $edge -ArgumentList "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--remote-debugging-port=9337", "--user-data-dir=$profile", "$base/" -PassThru
Start-Sleep -Seconds 4
$client = $null
try {
    $targets = Invoke-RestMethod "http://127.0.0.1:9337/json"
    $page = $targets | Where-Object { $_.url -like "*127.0.0.1:8765*" } | Select-Object -First 1
    $client = [System.Net.WebSockets.ClientWebSocket]::new()
    $client.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()

    $script:msgId = 0
    function Send-Cdp([string]$method, $params) {
        $script:msgId++; $id = $script:msgId
        $payload = @{ id = $id; method = $method; params = $params } | ConvertTo-Json -Depth 8 -Compress
        $client.SendAsync([ArraySegment[byte]]::new([Text.Encoding]::UTF8.GetBytes($payload)), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
        $deadline = (Get-Date).AddSeconds(20)
        while ((Get-Date) -lt $deadline) {
            $ms = New-Object System.IO.MemoryStream
            do {
                $buf = New-Object byte[] 262144
                $task = $client.ReceiveAsync([ArraySegment[byte]]::new($buf), [Threading.CancellationToken]::None)
                $task.Wait(10000) | Out-Null
                if (-not $task.IsCompleted) { break }
                $ms.Write($buf, 0, $task.Result.Count)
            } while (-not $task.Result.EndOfMessage)
            if (-not $task.IsCompleted) { continue }
            $txt = [Text.Encoding]::UTF8.GetString($ms.ToArray())
            $obj = $txt | ConvertFrom-Json
            if ($obj.id -eq $id) { return $obj }
        }
        return $null
    }

    $null = Send-Cdp "Emulation.setDeviceMetricsOverride" @{ width = 390; height = 844; deviceScaleFactor = 2; mobile = $true }
    $null = Send-Cdp "Page.enable" @{}
    $null = Send-Cdp "Page.reload" @{ ignoreCache = $true }
    Start-Sleep -Seconds 3
    $shot = Send-Cdp "Page.captureScreenshot" @{ format = "png"; captureBeyondViewport = $false }
    if (-not $shot.result.data) { throw "no screenshot data" }
    [System.IO.File]::WriteAllBytes($out, [Convert]::FromBase64String($shot.result.data))
    Write-Output ("saved " + $out + " " + (Get-Item $out).Length + " bytes")
} finally {
    if ($client) { try { $client.Dispose() } catch {} }
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
        Where-Object { $_.CommandLine -like "*$profile*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
