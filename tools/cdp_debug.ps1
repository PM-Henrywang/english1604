$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8765"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$profile = Join-Path $env:TEMP ("edge_dbg_" + [guid]::NewGuid().ToString("N"))
$proc = Start-Process $edge -ArgumentList "--headless=new", "--disable-gpu", "--remote-debugging-port=9335", "--user-data-dir=$profile", "$base/" -PassThru
Start-Sleep -Seconds 3
try {
    $targets = Invoke-RestMethod "http://127.0.0.1:9335/json"
    $page = $targets | Where-Object { $ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8765"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$profile = Join-Path $env:TEMP ("edge_dbg_" + [guid]::NewGuid().ToString("N"))
$proc = Start-Process $edge -ArgumentList "--headless=new", "--disable-gpu", "--remote-debugging-port=9335", "--user-data-dir=$profile", "$base/" -PassThru
Start-Sleep -Seconds 3
try {
    $targets = Invoke-RestMethod "http://127.0.0.1:9335/json"
    $page = $targets | Where-Object { $_.type -eq "page" } | Select-Object -First 1
    $client = [System.Net.WebSockets.ClientWebSocket]::new()
    $client.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
    $script:msgId = 0
    function Send-Js([string]$expr) {
        $script:msgId++; $id = $script:msgId
        $msg = @{ id = $id; method = "Runtime.evaluate"; params = @{ expression = $expr; awaitPromise = $true; returnByValue = $true } } | ConvertTo-Json -Depth 6 -Compress
        $bytes = [Text.Encoding]::UTF8.GetBytes($msg)
        $client.SendAsync([ArraySegment[byte]]::new($bytes), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
        $buf = New-Object byte[] 200000
        $deadline = (Get-Date).AddSeconds(5)
        while ((Get-Date) -lt $deadline) {
            $task = $client.ReceiveAsync([ArraySegment[byte]]::new($buf), [Threading.CancellationToken]::None)
            $task.Wait(2000) | Out-Null
            if (-not $task.IsCompleted) { continue }
            $obj = ([Text.Encoding]::UTF8.GetString($buf, 0, $task.Result.Count)) | ConvertFrom-Json
            if ($obj.id -eq $id) { return $obj }
        }
        return $null
    }
    Write-Output "--- act count ---"
    (Send-Js 'document.querySelectorAll("[data-act]").length').result | ConvertTo-Json -Compress
    Write-Output "--- st tab ---"
    (Send-Js 'typeof st + " | " + (st && st.tab) + " | words:" + (typeof WORDS!=="undefined" ? WORDS.length : -1)').result | ConvertTo-Json -Compress
    Write-Output "--- body text head ---"
    (Send-Js 'document.body.innerText.replace(/\n/g," / ").slice(0,160)').result | ConvertTo-Json -Compress
    Write-Output "--- click study ---"
    (Send-Js 'document.querySelector("[data-act=\"tab:study\"]") ? (document.querySelector("[data-act=\"tab:study\"]").click(), "clicked") : "no button"').result | ConvertTo-Json -Compress
    Start-Sleep -Milliseconds 800
    Write-Output "--- after click ---"
    (Send-Js 'st.tab + " | marks:" + document.querySelectorAll("[data-act^=\"mark:\"]").length + " | first:" + (document.querySelector("[data-act^=\"mark:\"]") ? document.querySelector("[data-act^=\"mark:\"]").getAttribute("data-act") : "-")').result | ConvertTo-Json -Compress
    $client.Dispose()
} finally {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}
.url -like "*127.0.0.1:8765*" } | Select-Object -First 1
    $client = [System.Net.WebSockets.ClientWebSocket]::new()
    $client.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
    $script:msgId = 0
    function Send-Js([string]$expr) {
        $script:msgId++; $id = $script:msgId
        $msg = @{ id = $id; method = "Runtime.evaluate"; params = @{ expression = $expr; awaitPromise = $true; returnByValue = $true } } | ConvertTo-Json -Depth 6 -Compress
        $bytes = [Text.Encoding]::UTF8.GetBytes($msg)
        $client.SendAsync([ArraySegment[byte]]::new($bytes), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
        $buf = New-Object byte[] 200000
        $deadline = (Get-Date).AddSeconds(5)
        while ((Get-Date) -lt $deadline) {
            $task = $client.ReceiveAsync([ArraySegment[byte]]::new($buf), [Threading.CancellationToken]::None)
            $task.Wait(2000) | Out-Null
            if (-not $task.IsCompleted) { continue }
            $obj = ([Text.Encoding]::UTF8.GetString($buf, 0, $task.Result.Count)) | ConvertFrom-Json
            if ($obj.id -eq $id) { return $obj }
        }
        return $null
    }
    Write-Output "--- act count ---"
    (Send-Js 'document.querySelectorAll("[data-act]").length').result | ConvertTo-Json -Compress
    Write-Output "--- st tab ---"
    (Send-Js 'typeof st + " | " + (st && st.tab) + " | words:" + (typeof WORDS!=="undefined" ? WORDS.length : -1)').result | ConvertTo-Json -Compress
    Write-Output "--- body text head ---"
    (Send-Js 'document.body.innerText.replace(/\n/g," / ").slice(0,160)').result | ConvertTo-Json -Compress
    Write-Output "--- click study ---"
    (Send-Js 'document.querySelector("[data-act=\"tab:study\"]") ? (document.querySelector("[data-act=\"tab:study\"]").click(), "clicked") : "no button"').result | ConvertTo-Json -Compress
    Start-Sleep -Milliseconds 800
    Write-Output "--- after click ---"
    (Send-Js 'st.tab + " | marks:" + document.querySelectorAll("[data-act^=\"mark:\"]").length + " | first:" + (document.querySelector("[data-act^=\"mark:\"]") ? document.querySelector("[data-act^=\"mark:\"]").getAttribute("data-act") : "-")').result | ConvertTo-Json -Compress
    $client.Dispose()
} finally {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}

