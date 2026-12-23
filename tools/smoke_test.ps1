# 冒烟测试：真点一遍打卡、背单词、勾任务，逐项核对电脑上的 data.json
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8765"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$today = (Get-Date).ToString("yyyy-MM-dd")

Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
    Where-Object { $_.CommandLine -like "*edge_cdp_*" -or $_.CommandLine -like "*edge_dbg_*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 800

Invoke-RestMethod -Uri "$base/api/data" -Method Put -Body "{}" -ContentType "application/json" -Headers @{ "X-Replace" = "1" } | Out-Null

$profile = Join-Path $env:TEMP ("edge_cdp_" + [guid]::NewGuid().ToString("N"))
$proc = Start-Process $edge -ArgumentList "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--remote-debugging-port=9336", "--user-data-dir=$profile", "$base/" -PassThru
Start-Sleep -Seconds 4
$client = $null
$pass = 0; $fail = 0

try {
    $targets = Invoke-RestMethod "http://127.0.0.1:9336/json"
    $page = $targets | Where-Object { $_.url -like "*127.0.0.1:8765*" } | Select-Object -First 1
    if (-not $page) { throw "no app target" }
    $client = [System.Net.WebSockets.ClientWebSocket]::new()
    $client.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
    $script:msgId = 0
    function Send-Js([string]$expr) {
        $script:msgId++; $id = $script:msgId
        $msg = @{ id = $id; method = "Runtime.evaluate"; params = @{ expression = $expr; awaitPromise = $true; returnByValue = $true } } | ConvertTo-Json -Depth 6 -Compress
        $client.SendAsync([ArraySegment[byte]]::new([Text.Encoding]::UTF8.GetBytes($msg)), [Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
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
    function Check($name, $ok) {
        if ($ok) { $script:pass++; Write-Output ("  PASS  " + $name) } else { $script:fail++; Write-Output ("  FAIL  " + $name) }
    }

    Write-Output "1) 打开首页"
    Check "1604 个词已加载" ((Send-Js 'WORDS.length').result.value -eq 1604)

    Write-Output "2) 打卡"
    $null = Send-Js 'document.querySelector("[data-act=\"checkin\"]").click()'
    Start-Sleep -Milliseconds 1200
    $d = Invoke-RestMethod "$base/api/data"
    Check ("checkins 里有今天 " + $today) ($d.checkins -contains $today)

    Write-Output "3) 勾任务"
    $null = Send-Js 'document.querySelector("[data-act=\"task:neww\"]").click()'
    Start-Sleep -Milliseconds 800
    Check "任务勾选状态变了" ((Send-Js 'st.tasks.neww ? "on" : "off"').result.value -eq "on")

    Write-Output "4) 背单词"
    $null = Send-Js 'document.querySelector("[data-act=\"tab:study\"]").click()'
    Start-Sleep -Milliseconds 800
    Check "第一张卡有三个按钮" ((Send-Js 'document.querySelectorAll("[data-act^=\"mark:\"]").length').result.value -eq 3)
    $null = Send-Js 'document.querySelector("[data-act=\"mark:1\"]").click()'
    Start-Sleep -Milliseconds 1500
    $d = Invoke-RestMethod "$base/api/data"
    Check ("marks = {1:1}，实际 " + ($d.marks | ConvertTo-Json -Compress)) (($d.marks | ConvertTo-Json -Compress) -eq '{"1":1}')
    $todayRec = $d.daily.$today
    if ($null -eq $todayRec) { $recText = "无" } else { $recText = $todayRec | ConvertTo-Json -Compress }
    Check ("daily 记下新学 1 个，实际 " + $recText) ($null -ne $todayRec -and $todayRec.new -eq 1)

    Write-Output "5) 刷新后进度还在"
    $null = Send-Js 'location.reload()'
    Start-Sleep -Seconds 2
    Check "刷新后 marks 仍是 1 个" ((Send-Js 'st.marks.size').result.value -eq 1)

    Write-Output "6) 设置能存"
    $null = Send-Js 'st.settings.dailyNew=25; queueSave(); "ok"'
    Start-Sleep -Milliseconds 1200
    $d = Invoke-RestMethod "$base/api/data"
    Check ("settings.dailyNew = 25") ($d.settings.dailyNew -eq 25)

    Write-Output ""
    Write-Output ("结果：pass " + $pass + " / fail " + $fail)
} finally {
    if ($client) { try { $client.Dispose() } catch {} }
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
        Where-Object { $_.CommandLine -like "*$profile*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
