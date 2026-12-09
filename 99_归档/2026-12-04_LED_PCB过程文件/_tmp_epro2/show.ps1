param([string]$File)
Add-Type -AssemblyName System.Web.Extensions
$raw = [System.IO.File]::ReadAllText($File, [System.Text.Encoding]::UTF8)
$ser = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$ser.MaxJsonLength = 200000000
$outer = $ser.DeserializeObject($raw)
if ($outer.ContainsKey('success') -and -not $outer['success']) { "ERROR: $($outer['error'])"; exit }
$res = $outer['result']
if ($res -is [string]) {
  if ($res.TrimStart().StartsWith('{') -or $res.TrimStart().StartsWith('[')) {
    try { $inner = $ser.DeserializeObject($res) } catch { $res; exit }
  } else { $res; exit }
} else { $inner = $res }
$inner | ConvertTo-Json -Depth 30
