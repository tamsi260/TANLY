param(
  [Parameter(Mandatory=$true)][string]$JsPath,
  [int]$Port = 49620,
  [int]$TimeoutSec = 120,
  [string]$OutFile
)
Add-Type -AssemblyName System.Net.Http
$js = [System.IO.File]::ReadAllText($JsPath, [System.Text.Encoding]::UTF8)
$bodyObj = @{ code = $js }
$bodyJson = $bodyObj | ConvertTo-Json -Compress -Depth 5

$client = New-Object System.Net.Http.HttpClient
$client.Timeout = [TimeSpan]::FromSeconds($TimeoutSec)
$content = New-Object System.Net.Http.StringContent($bodyJson, [System.Text.Encoding]::UTF8, "application/json")
$resp = $client.PostAsync("http://127.0.0.1:$Port/execute", $content).Result
$bytes = $resp.Content.ReadAsByteArrayAsync().Result
$text = [System.Text.Encoding]::UTF8.GetString($bytes)
$client.Dispose()

if ($OutFile) {
  [System.IO.File]::WriteAllText($OutFile, $text, (New-Object System.Text.UTF8Encoding($false)))
  "Saved $($text.Length) chars to $OutFile"
} else {
  $text
}
