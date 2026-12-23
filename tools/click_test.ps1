# 用 Edge 的 DevTools 协议真点一下页面，验证"点完就自动存到电脑"
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8765"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# 0) 关掉之前测试留下的无人浏览器（只认临时 profile，不动用户自己的窗口）
#    否则旧页面会用内存里的旧状态把清空覆盖回去
Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
    Where-Object { $_.CommandLine -like "*edge_cdp_*" -or $_.CommandLine -like "*edge_dbg_*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 800

# 1) 清空数据（X-Replace 整份覆盖）
Invoke-RestMethod -Uri "$base/api/data" -Method Put -Body "{}" -ContentType "application/json" -Headers @{ "X-Replace" = "1" } | Out-Null
$d0 = Invoke-RestMethod "$base/api/data"
Write-Output ("after reset marks: " + ($d0.marks | ConvertTo-Json -Compress))

$profile = Join-Path $env:TEMP ("edge_cdp_" + [guid]::NewGuid().ToString("N"))
$proc = Start-Process $edge -ArgumentList "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--remote-debugging-port=9334", "--user-data-dir=$profile", "$base/" -PassThru
Start-Sleep -Seconds 4
$client = $null

try {
    $targets = Invoke-RestMethod "http://127.0.0.1:9334/json"
    $page = $targets | Where-Object { $_.url -like "*127.0.0.1:8765*" } | Select-Object -First 1
    if (-not $page) { throw ("no app target; targets: " + ($targets | ForEach-Object { $_.url }) -join ", ") }

    $client = [System.Net.WebSockets.ClientWebSocket]::new()
    $client.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()

    $script:msgId = 0
    function Send-Js([string]$expr) {
        $script:msgId++
        $id = $script:msgId
        $msg = @{ id = $id; method = "Runtime.evaluate"; params = @{ expression = $expr; awaitPromise = $true; returnByValue = $true } } | ConvertTo-Json -Depth 6 -Compress
        $bytes = [Text.Encoding]::UTF8.GetBytes($msg)
        $client.SendAsync([ArraySegment[byte]]::new($bytes), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
        $buf = New-Object byte[] 65536
        $deadline = (Get-Date).AddSeconds(5)
        while ((Get-Date) -lt $deadline) {
            $task = $client.ReceiveAsync([ArraySegment[byte]]::new($buf), [Threading.CancellationToken]::None)
            $task.Wait(2000) | Out-Null
            if (-not $task.IsCompleted) { continue }
            $obj = ([Text.Encoding]::UTF8.GetString($buf, 0, $task.Result.Count)) | ConvertFrom-Json
            if ($obj.id -eq $id) { return $obj.result }
        }
        return $null
    }

    Write-Output ("words loaded: " + (Send-Js 'typeof WORDS!=="undefined" ? WORDS.length : -1').result.value)
    $null = Send-Js 'document.querySelector("[data-act=\"tab:study\"]").click()'
    Start-Sleep -Milliseconds 800
    Write-Output ("mark buttons on study page: " + (Send-Js 'document.querySelectorAll("[data-act^=\"mark:\"]").length').result.value)

    $null = Send-Js 'document.querySelector("[data-act=\"mark:1\"]").click()'
    Start-Sleep -Seconds 2

    $d = Invoke-RestMethod "$base/api/data"
    $marks = $d.marks | ConvertTo-Json -Compress
    Write-Output ("marks on server: " + $marks)
    Write-Output ("saved after one click: " + ($marks -eq '{"1":1}'))
} finally {
    if ($client) { try { $client.Dispose() } catch {} }
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
        Where-Object { $_.CommandLine -like "*$profile*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
