param([string]$Url="http://127.0.0.1:8765/", [string]$OutDir="E:\dsh-workspace\english1604\shots", [int]$W=390, [int]$H=844)

$ErrorActionPreference = "Stop"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$port = 9346
$stamp = [DateTime]::Now.Ticks
$udd = Join-Path $env:TEMP ("edge_all_" + $stamp)
$proc = Start-Process -FilePath $edge -PassThru -ArgumentList @(
  "--headless=new","--disable-gpu","--hide-scrollbars","--no-first-run","--no-default-browser-check",
  "--disable-sync","--remote-debugging-port=$port","--user-data-dir=$udd","--window-size=$W,$H",
  ($Url + "?v=" + $stamp))
Start-Sleep -Milliseconds 2500

$targets = Invoke-RestMethod "http://127.0.0.1:$port/json" -TimeoutSec 5
$page = $targets | Where-Object { $_.url -like "*8765*" } | Select-Object -First 1
$ws = [System.Net.WebSockets.ClientWebSocket]::new()
$ws.ConnectAsync([Uri]$page.webSocketDebuggerUrl, [Threading.CancellationToken]::None).Wait()
$script:msgId = 0

function Call($method, $params){
  $script:msgId++
  $myId = $script:msgId
  $obj = @{ id = $myId; method = $method; params = $params }
  $json = $obj | ConvertTo-Json -Depth 10 -Compress
  $ws.SendAsync([ArraySegment[byte]]::new([Text.Encoding]::UTF8.GetBytes($json)),
    [System.Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait()
  $buf = New-Object byte[] 4194304
  while($true){
    $ms = [IO.MemoryStream]::new()
    do {
      $r = $ws.ReceiveAsync([ArraySegment[byte]]::new($buf), [Threading.CancellationToken]::None).Result
      $ms.Write($buf, 0, $r.Count)
    } while(-not $r.EndOfMessage)
    $txt = [Text.Encoding]::UTF8.GetString($ms.ToArray())
    $m = $txt | ConvertFrom-Json
    if($m.PSObject.Properties.Name -contains "id" -and $m.id -eq $myId){ return $m }
  }
}
function EvalJs($expr){
  $r = Call "Runtime.evaluate" @{ expression = $expr; returnByValue = $true }
  if($r.exceptionDetails){ return "JS-ERROR: " + $r.exceptionDetails.text }
  return $r.result.result.value
}
function ClickAct([string]$act){
  $expr = "(function(){var a=document.querySelectorAll('[data-act]');for(var i=0;i<a.length;i++){if(a[i].dataset.act==='" + $act + "'){a[i].click();return 'ok';}}return 'none';})()"
  return EvalJs $expr
}
function Shot($name){
  $r = Call "Page.captureScreenshot" @{ format = "png" }
  [IO.File]::WriteAllBytes((Join-Path $OutDir $name), [Convert]::FromBase64String($r.result.data))
  Write-Output ("  saved " + $name)
}

Call "Runtime.enable" @{} | Out-Null
Start-Sleep -Milliseconds 1500

Write-Output ("words: " + (EvalJs "WORDS.length"))
Write-Output ("st.tab: " + (EvalJs "st.tab"))

foreach($tab in @("home","study","list","report","review","quiz")){
  Write-Output ("  click tab:" + $tab + " -> " + (ClickAct ("tab:" + $tab)))
  Start-Sleep -Milliseconds 550
  Shot ("app_" + $tab + ".png")
}

Write-Output ("study -> " + (ClickAct "tab:study"))
Start-Sleep -Milliseconds 400
Write-Output ("flip -> " + (EvalJs "(function(){var c=document.querySelector('.wordcard'); if(!c) return 'no-card'; c.click(); return 'clicked';})()"))
Start-Sleep -Milliseconds 450
Shot "app_study_flip.png"
Write-Output ("tips: " + (EvalJs "(function(){var t=document.querySelector('.tips'); return t? t.innerText.replace(/\n/g,' | ').slice(0,150):'NO-TIPS';})()"))
Write-Output ("speak: " + (EvalJs "(function(){try{say('hello');return 'ok voices='+speechSynthesis.getVoices().length;}catch(e){return 'ERR '+e.message;}})()"))

$ws.Dispose()
Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
