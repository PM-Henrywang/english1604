param([string]$Url="http://127.0.0.1:8765/", [string]$Out="E:\dsh-workspace\english1604\shots\flip.png", [int]$W=390, [int]$H=844)

$ErrorActionPreference = "Stop"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$port = 9342
$stamp = [DateTime]::Now.Ticks
$udd = Join-Path $env:TEMP ("edge_flip_" + $port + "_" + $stamp)
$target = $Url + "?v=" + $stamp
$proc = Start-Process -FilePath $edge -PassThru -ArgumentList @(
  "--headless=new","--disable-gpu","--hide-scrollbars","--no-first-run","--no-default-browser-check",
  "--disable-sync","--remote-debugging-port=$port","--user-data-dir=$udd",
  "--window-size=$W,$H",$target)
Start-Sleep -Milliseconds 2500

$targets = Invoke-RestMethod "http://127.0.0.1:$port/json" -TimeoutSec 5
$page = $targets | Where-Object { $_.type -eq "page" -and $_.url -like "*8765*" } | Select-Object -First 1
if(-not $page){ $page = $targets | Where-Object { $_.type -eq "page" } | Select-Object -First 1 }
$ws = [System.Net.WebSockets.ClientWebSocket]::new()
$ws.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
$script:msgId = 0

function Send-Msg($obj){
  $script:msgId++
  $myId = $script:msgId
  $obj["id"] = $myId
  $json = $obj | ConvertTo-Json -Depth 10 -Compress
  $bytes = [Text.Encoding]::UTF8.GetBytes($json)
  $ws.SendAsync([ArraySegment[byte]]::new($bytes), [System.Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
  $buf = New-Object byte[] 2097152
  while($true){
    $ms = [IO.MemoryStream]::new()
    do {
      $r = $ws.ReceiveAsync([ArraySegment[byte]]::new($buf), [Threading.CancellationToken]::None).Result
      $ms.Write($buf, 0, $r.Count)
    } while(-not $r.EndOfMessage)
    $txt = [Text.Encoding]::UTF8.GetString($ms.ToArray())
    $m = $txt | ConvertFrom-Json
    if($m.PSObject.Properties.Name -contains "id" -and $m.id -eq $myId){ return $txt }
  }
}

Send-Msg @{method="Runtime.enable"} | Out-Null
Start-Sleep -Milliseconds 1200
$r1 = Send-Msg @{method="Runtime.evaluate"; params=@{expression="(function(){var t=document.querySelector('[data-act=\""tab:study\""]'); if(t) t.click(); return 'tab';})()"; returnByValue=$true}}
Write-Output ("tab: " + (($r1 | ConvertFrom-Json).result.result.value))
Start-Sleep -Milliseconds 600
$r1b = Send-Msg @{method="Runtime.evaluate"; params=@{expression="(function(){var c=document.querySelector('.wordcard'); if(!c) return 'no-card'; c.click(); return 'clicked';})()"; returnByValue=$true}}
Write-Output ("flip: " + (($r1b | ConvertFrom-Json).result.result.value))
Start-Sleep -Milliseconds 800
$r2 = Send-Msg @{method="Runtime.evaluate"; params=@{expression="(function(){var t=document.querySelector('.tips'); var v=(typeof say==='function'); var vs=(window.speechSynthesis? speechSynthesis.getVoices().length : -1); return (t? t.innerText.replace(/\n/g,' | '):'NO-TIPS') + \"" [voices=\"" + vs + \"" say=\"" + v + \""]\"";})()"; returnByValue=$true}}
Write-Output ("tips: " + (($r2 | ConvertFrom-Json).result.result.value))
$shot = Send-Msg @{method="Page.captureScreenshot"; params=@{format="png"; captureBeyondViewport=$false}}
$b64 = ($shot | ConvertFrom-Json).result.data
[IO.File]::WriteAllBytes($Out, [Convert]::FromBase64String($b64))
Write-Output ("saved " + $Out + " " + (Get-Item $Out).Length + " bytes")
$ws.Dispose()
Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
