# PowerPoint 에서 발표자료를 1920x1080 PNG 로 내보낸다 (읽기 전용으로 열기)
param($pptx, $out)
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open($pptx, $true, $false, $false)
New-Item -ItemType Directory -Force -Path $out | Out-Null
$pres.Export($out, "PNG", 1920, 1080)
$pres.Close(); $ppt.Quit()
