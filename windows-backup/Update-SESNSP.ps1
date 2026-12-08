<#
Mexico Docket: download the newest SESNSP victims data (2026 and later) from datos.gob.mx
and pack it into a zip you can hand over. Needs nothing installed: Windows PowerShell 5.1 or newer.

Normal use: double-click Run-SESNSP-update.bat (it calls this script).
If the website refuses the automatic download, see HOW-TO.txt, "If it fails".
#>
param(
  [string]$OutFolder = (Join-Path $PSScriptRoot 'SESNSP-update'),
  [int]$FirstYear = 2026,
  [string]$FromCsv = '',   # optional: a CSV you downloaded by hand from datos.gob.mx
  [int]$Year = 2026        # only used with -FromCsv
)
$ErrorActionPreference = 'Stop'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}
Add-Type -AssemblyName System.Web.Extensions
$ser = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$ser.MaxJsonLength = [int]::MaxValue
$api = 'https://www.datos.gob.mx/api/3/action/'
$fields = @('Ano','Clave_Ent','Entidad','Bien juridico afectado','Tipo de delito','Subtipo de delito','Modalidad','Sexo','Rango de edad',
  'Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre')
$dataDir = Join-Path $OutFolder 'data'
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null

function Get-Api([string]$action, [string]$query) {
  $url = $api + $action + '?' + $query
  $last = $null
  for ($i = 1; $i -le 4; $i++) {
    try {
      $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 120 -Headers @{ 'User-Agent' = 'Mozilla/5.0' }
      $text = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
      $obj = $ser.DeserializeObject($text)
      if ($obj['success']) { return $obj['result'] }
      $last = 'API said no'
    } catch { $last = $_.Exception.Message }
    Start-Sleep -Seconds (3 * $i)
  }
  throw "Could not reach datos.gob.mx ($action): $last"
}
function Q([object]$v) {
  if ($null -eq $v) { return '' }
  $s = [string]$v
  if ($s -match '[,"\r\n]') { return '"' + $s.Replace('"', '""') + '"' }
  return $s
}
function Write-Meta([int]$y, $name, $modified, [int]$rows, [int]$through, $resId) {
  $meta = [ordered]@{
    year = $y; resource_id = $resId; resource_name = $name; dataset = "incidencia_delictiva_$y"
    dataset_modified = $modified; fetched = (Get-Date -Format 'yyyy-MM-dd'); rows = $rows; through_month = $through
    source_url = "https://www.datos.gob.mx/es/dataset/incidencia_delictiva_$y"
  }
  $json = ($meta | ConvertTo-Json)
  [IO.File]::WriteAllText((Join-Path $dataDir "sesnsp_${y}_meta.json"), $json, (New-Object Text.UTF8Encoding($false)))
}

if ($FromCsv -ne '') {
  # Hand-downloaded file: keep it as is (the site's build reads UTF-8 or Latin-1).
  Copy-Item -LiteralPath $FromCsv -Destination (Join-Path $dataDir "sesnsp_${Year}_victimas.csv") -Force
  Write-Meta $Year 'file downloaded by hand from datos.gob.mx by the site owner' '' 0 0 ''
  Write-Host "Copied $FromCsv"
} else {
  $y = $FirstYear
  $got = 0
  while ($y -le (Get-Date).Year + 1) {
    try { $pkg = Get-Api 'package_show' ('id=incidencia_delictiva_' + $y) }
    catch { if ($y -gt $FirstYear) { break } else { throw } }
    $res = $null
    foreach ($r in $pkg['resources']) {
      $n = ([string]$r['name']).ToLower()
      $n = $n.Replace([string][char]0xED, 'i')   # i with accent
      if ($n.Contains('victimas') -and $n.Contains('estatal') -and -not $n.Contains('municipal')) { $res = $r; break }
    }
    if ($null -eq $res) { throw "No state victims file found for $y" }
    Write-Host "Downloading $y : $($res['name'])"
    $csvPath = Join-Path $dataDir "sesnsp_${y}_victimas.csv"
    $sw = New-Object IO.StreamWriter($csvPath, $false, (New-Object Text.UTF8Encoding($false)))
    $sw.WriteLine(($fields -join ','))
    $off = 0; $count = 0; $through = 0
    while ($true) {
      $d = Get-Api 'datastore_search' ("resource_id=$($res['id'])&limit=20000&offset=$off")
      $recs = $d['records']
      if ($recs.Count -eq 0) { break }
      foreach ($rec in $recs) {
        $line = New-Object System.Collections.Generic.List[string]
        foreach ($f in $fields) { if ($rec.ContainsKey($f)) { $line.Add((Q $rec[$f])) } else { $line.Add('') } }
        $sw.WriteLine(($line -join ','))
        for ($m = 9; $m -lt 21; $m++) {
          $v = 0.0
          $cell = ''
          if ($rec.ContainsKey($fields[$m])) { $cell = [string]$rec[$fields[$m]] }
          if ([double]::TryParse($cell, [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$v) -and $v -ne 0 -and ($m - 8) -gt $through) { $through = $m - 8 }
        }
        $count++
      }
      $off += $recs.Count
      Write-Host "  $count rows..."
      if ($off -ge [int]$d['total']) { break }
    }
    $sw.Close()
    if ($count -lt 1000) { throw "Only $count rows for $y, something is wrong. Nothing was uploaded." }
    Write-Meta $y ([string]$res['name']) ([string]$pkg['metadata_modified']) $count $through ([string]$res['id'])
    Write-Host "  done: $count rows, data through month $through"
    $got++
    $y++
  }
  if ($got -eq 0) { throw 'Nothing downloaded.' }
}

$zip = Join-Path $OutFolder ('sesnsp-update-' + (Get-Date -Format 'yyyy-MM-dd') + '.zip')
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path $dataDir -DestinationPath $zip
Write-Host ''
Write-Host 'Done. Your file is:'
Write-Host "  $zip"
Write-Host 'Next step: put that zip in the "By Agent" OneDrive folder (or send it on WhatsApp) and say "new SESNSP file".'
Start-Process explorer.exe $OutFolder
