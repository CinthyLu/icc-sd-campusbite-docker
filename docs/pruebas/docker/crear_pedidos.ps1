# Hecho con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho
param(
  [int]$Cantidad = 30,
  [int]$PausaMs = 500,
  [string]$Etiqueta = "prueba",
  [string]$Url = "http://localhost:8080/api/pedidos"
)

$body = '{"idEstudiante":"0102030405","items":[{"idProducto":"SAN-01","cantidad":1}]}'
$codigos = @{}

for ($i = 1; $i -le $Cantidad; $i++) {
  try {
    $r = Invoke-WebRequest -UseBasicParsing -Method Post -Uri $Url -TimeoutSec 10 `
      -Headers @{ "Idempotency-Key" = "$Etiqueta-$i" } -ContentType "application/json" -Body $body
    $codigo = [string][int]$r.StatusCode
  } catch {
    $codigo = if ($_.Exception.Response) { [string][int]$_.Exception.Response.StatusCode } else { "sin respuesta" }
  }
  "{0}  {1,3}  {2}" -f (Get-Date -Format "HH:mm:ss"), $i, $codigo
  $codigos[$codigo] = 1 + $codigos[$codigo]
  Start-Sleep -Milliseconds $PausaMs
}

""
$codigos.GetEnumerator() | Sort-Object Name | ForEach-Object { "{0}: {1}" -f $_.Name, $_.Value }
