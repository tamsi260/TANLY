$ErrorActionPreference="Stop"
$listener=[System.Net.HttpListener]::new()
$listener.Prefixes.Add("http://127.0.0.1:49620/")
$timeout=[Threading.CancellationTokenSource]::new(75000)
$ct=$timeout.Token
function Send-BridgeData($obj) {
  $bytes=[Text.Encoding]::UTF8.GetBytes(($obj|ConvertTo-Json -Compress))
  $ws.SendAsync([ArraySegment[byte]]::new($bytes),[Net.WebSockets.WebSocketMessageType]::Text,$true,$ct).GetAwaiter().GetResult() | Out-Null
}
try {
  $listener.Start()
  $check='const ids = {"057ce269b9d14c02":"PCB1_V5_4","50f0b18b54174c8c":"PCB3_V5_4"};
const read = async () => {
 const pcb = await eda.dmt_Pcb.getCurrentPcbInfo();
 const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
 return pcb && pcb.uuid === doc?.uuid && ids[pcb.uuid] === pcb.name ? pcb.uuid : null;
};
const id = await read();
if (!id) return {status:"skipped", reason:"V5.4 PCB not active or imported with different IDs"};
const passed = await eda.pcb_Drc.check(true,false,false);
if ((await read()) !== id) return {status:"discarded"};
return {status:passed===true?"passed":passed===false?"failed":"unknown", board:ids[id],id};'
  $sessions=@()
  while(!$ct.IsCancellationRequested){
  $ctx=$listener.GetContextAsync().WaitAsync($ct).GetAwaiter().GetResult()
  if ($ctx.Request.Url.AbsolutePath -ne '/eda' -or !$ctx.Request.IsWebSocketRequest) {throw 'unexpected path'}
  $ws=$ctx.AcceptWebSocketAsync([System.Management.Automation.Language.NullString]::Value).GetAwaiter().GetResult().WebSocket
  $sessions+=$ws
  Send-BridgeData @{type='handshake';service='easyeda-bridge';timestamp=[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()}
  $buf=[byte[]]::new(65536)
  while(!$ct.IsCancellationRequested){
    $r=$ws.ReceiveAsync([ArraySegment[byte]]::new($buf),$ct).GetAwaiter().GetResult()
    if ($r.Count -eq 0){break}
    $msg=[Text.Encoding]::UTF8.GetString($buf,0,$r.Count)|ConvertFrom-Json
    if($msg.type -eq 'register'){
      Send-BridgeData @{type='execute';id='v54-read';code=$check}
    } elseif($msg.id -eq 'v54-read') { $msg | ConvertTo-Json -Depth 6; if($msg.result.status -in @("passed","failed")){return}; break }
  }
  }
} catch {if(!$ct.IsCancellationRequested){throw};Write-Output "Timeout: no verified V5.4 board result."} finally {foreach($socket in $sessions){$socket.Dispose()}; $listener.Close();$timeout.Dispose()}
