param([string]$deck, [string]$out)
New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem $out -Filter "s*.png" | Remove-Item -Force
$pp = New-Object -ComObject PowerPoint.Application
try {
  $p = $pp.Presentations.Open($deck, $true, $false, $false)
  foreach ($s in $p.Slides) { $s.Export((Join-Path $out ("s{0:D2}.png" -f $s.SlideIndex)), "PNG", 1600, 900) }
  $p.Close()
} finally { $pp.Quit() }
"rendered"
