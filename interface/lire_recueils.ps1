param([Parameter(Mandatory)][int[]]$Livres, [int]$Max = 100000, [string]$Sortie = "chants.jsonl")
$Sortie = [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Sortie))
# Lecture seule : parcourt les chants des recueils choisis dans l'arbre et copie leurs paroles (Ctrl+A, Ctrl+C).
# -Livres : n° des recueils dans l'arbre (0 = premier). Sortie : une ligne JSON par chant {titre, paroles}.
# S'arrête net si VideoPsalm n'est plus au premier plan.
Add-Type -AssemblyName WindowsBase, System.Windows.Forms, System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @"
using System; using System.Runtime.InteropServices;
public class U { [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y); [DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); }
"@
function Garde { if ([U]::GetForegroundWindow() -ne $script:hvp) { throw "VideoPsalm n est plus au premier plan : arret" } }
function Clic($x, $y) { Garde; [U]::SetCursorPos($x, $y); [U]::mouse_event(2,0,0,0,0); [U]::mouse_event(4,0,0,0,0); Start-Sleep -Milliseconds 250 }
function Molette { Garde; [U]::SetCursorPos(200, 700); for ($w = 0; $w -lt 60; $w++) { [U]::mouse_event(0x800,0,0,120,0); Start-Sleep -Milliseconds 20 }; Start-Sleep -Milliseconds 400 }
function Touche($k) { Garde; [System.Windows.Forms.SendKeys]::SendWait($k); Start-Sleep -Milliseconds 150 }
$script:racine = $null
function Titre {
  $all = $script:racine.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  foreach ($e in $all) { $n = $e.Current.Name; if ($n -match '\(\w+ \d+\)$' -and $e.Current.ClassName -like 'WindowsForms10.Window.8*') { return $n } }
  return ""
}
function LigneSelectionnee {   # cherche la ligne surlignée en bleu dans l'arbre des recueils
  $bmp = New-Object System.Drawing.Bitmap 1, 520; $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(300, 515, 0, 0, $bmp.Size); $g.Dispose()
  for ($i = 0; $i -lt 520; $i++) { $c = $bmp.GetPixel(0, $i); if ($c.B -gt 150 -and $c.R -lt 140 -and $c.B - $c.R -gt 60) { $bmp.Dispose(); return 515 + $i + 7 } }
  $bmp.Dispose(); return -1
}
function RevenirArbre { $y = LigneSelectionnee; if ($y -lt 0) { throw "ligne sélectionnée introuvable" }; Clic 300 $y }

$h = (Get-Process VideoPsalm).MainWindowHandle; $script:hvp = $h; [U]::ShowWindow($h, 3) | Out-Null; [U]::SetForegroundWindow($h) | Out-Null; Start-Sleep 1; $script:racine = [System.Windows.Automation.AutomationElement]::FromHandle($h)
Clic 200 497; Touche "^a"; Touche "{DEL}"; Start-Sleep 2           # recherche vide
$out = [System.IO.StreamWriter]::new($Sortie, $false, (New-Object System.Text.UTF8Encoding $false))
$n = 0
Molette; for ($r = 0; $r -lt 15; $r++) { Clic 300 (530 + 18 * $r); Touche "{LEFT}" }   # replie tout, de haut en bas
foreach ($k in $Livres) {
  Molette; Clic 300 (530 + 18 * $k); Start-Sleep 1
  Touche "{RIGHT}"; Start-Sleep 1
  $abr = ""
  $prec = ""; $i = 0
  while ($i -lt $Max) {
    Touche "{DOWN}"; Start-Sleep -Milliseconds 600
    $t = Titre
    if ($t -notmatch '\((\w+) \d+\)$' -or $t -eq $prec) { "fin sur titre [$t]"; break }   # sorti du recueil
    if (-not $abr) { $abr = $Matches[1] } elseif ($Matches[1] -ne $abr) { "autre recueil [$t]"; break }
    [System.Windows.Forms.Clipboard]::Clear()
    Clic 900 400; Touche "^a"; Touche "^c"; Start-Sleep -Milliseconds 300
    $txt = [System.Windows.Forms.Clipboard]::GetText()
    $out.WriteLine((@{ titre = $t; paroles = $txt } | ConvertTo-Json -Compress)); $out.Flush()
    $prec = $t; $i++; $n++
    RevenirArbre
  }
  Touche "{UP}"; Touche "{LEFT}"; Touche "{LEFT}"; Start-Sleep 1   # replie le recueil lu
  "$abr : $i chants"
}
$out.Close(); "TOTAL $n"



