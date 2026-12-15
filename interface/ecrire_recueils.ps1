param([Parameter(Mandatory)][string]$Plan, [int[]]$Livres = @(), [string[]]$Codes = @(), [int]$Saut = 0, [int]$Max = 100000, [string]$Journal = "ecriture.log")
$Journal = [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Journal))
# Écrit les chants corrigés dans VideoPsalm par son interface : colle les paroles puis le titre.
# Avant de coller, vérifie que les paroles affichées sont bien celles du plan ("avant") ; sinon le chant est sauté.
# -Livres : n° des recueils dans l'arbre (0 = premier), parcourus chant par chant.
# -Codes  : chants à traiter un par un par la recherche (ex. "ABC 12"), utile si un recueil est trié par titre.
# S'arrête net si VideoPsalm n'est plus au premier plan. Rien n'est enregistré : fermer VideoPsalm et répondre « Oui ».
Add-Type -AssemblyName WindowsBase, System.Windows.Forms, System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @"
using System; using System.Runtime.InteropServices;
public class U { [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y); [DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); }
"@
function Garde { if ([U]::GetForegroundWindow() -ne $script:hvp) { throw "VideoPsalm n est plus au premier plan : arret" } }
function Clic($x, $y) { Garde; [U]::SetCursorPos($x, $y) | Out-Null; [U]::mouse_event(2,0,0,0,0); [U]::mouse_event(4,0,0,0,0); Start-Sleep -Milliseconds 250 }
function ClicDroit($x, $y) { [U]::SetCursorPos($x, $y) | Out-Null; [U]::mouse_event(8,0,0,0,0); [U]::mouse_event(16,0,0,0,0); Start-Sleep -Milliseconds 600 }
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

$table = @{}; foreach ($e in (Get-Content -Raw -Encoding UTF8 $Plan | ConvertFrom-Json)) { $table[$e.code] = $e }
function Norm($t) { return (($t -replace "`r", "").Trim()) }
function Coller($txt) { [System.Windows.Forms.Clipboard]::SetText($txt); Start-Sleep -Milliseconds 200; Touche "^a"; Touche "^v"; Start-Sleep -Milliseconds 500 }
function Copier { [System.Windows.Forms.Clipboard]::Clear(); Clic 900 400; Touche "^a"; Touche "^c"; Start-Sleep -Milliseconds 300; return [System.Windows.Forms.Clipboard]::GetText() }

$h = (Get-Process VideoPsalm).MainWindowHandle; $script:hvp = $h; [U]::ShowWindow($h, 3) | Out-Null; [U]::SetForegroundWindow($h) | Out-Null; Start-Sleep 1; $script:racine = [System.Windows.Automation.AutomationElement]::FromHandle($h)
Clic 200 497; Touche "^a"; Touche "{DEL}"; Start-Sleep 5
$log = [System.IO.StreamWriter]::new($Journal, $true, (New-Object System.Text.UTF8Encoding $false))
function Log($m) { $log.WriteLine($m); $log.Flush(); $m }

if ($Codes.Count) {
  foreach ($code in $Codes) {
    $e = $table[$code]; $ok = $false
    Clic 200 497; [System.Windows.Forms.Clipboard]::SetText($e.titre); Touche "^a"; Touche "^v"; Start-Sleep 3
    for ($r = 0; $r -lt 14 -and -not $ok; $r++) {
      Clic 300 (522 + 18 * $r); Start-Sleep -Milliseconds 900
      if ((Titre) -like "*($code)") {
        $ok = $true
        $avant = Copier
        if ((Norm $avant) -eq (Norm $e.apres)) { Log "DEJA $code" }
        elseif ((Norm $avant) -ne (Norm $e.avant)) { Log "SAUTE $code : paroles différentes du plan" }
        else {
          Coller ($e.apres -replace "`r?`n", "`r`n")
          if ((Norm (Copier)) -ne (Norm $e.apres)) { Log "ATTENTION $code : vérif paroles différente" }
          if ($e.nouveau_titre -ne $e.titre) { Clic 1000 223; Coller $e.nouveau_titre; Touche "{TAB}"; Start-Sleep -Milliseconds 400 }
          Log "OK $code"
        }
      }
    }
    if (-not $ok) { Log "INTROUVABLE $code" }
  }
  Clic 200 497; Touche "^a"; Touche "{DEL}"
  $log.Close(); return
}
$n = 0
Molette; for ($r = 0; $r -lt 15; $r++) { Clic 300 (530 + 18 * $r); Touche "{LEFT}" }
foreach ($k in $Livres) {
  Molette; Clic 300 (530 + 18 * $k); Start-Sleep 1
  Touche "{RIGHT}"; Start-Sleep 1
  for ($d = 0; $d -lt $Saut; $d++) { Touche "{DOWN}" }; Start-Sleep 1
  $abr = ""; $prec = ""; $i = 0; $faits = 0
  while ($faits -lt $Max) {
    Touche "{DOWN}"; Start-Sleep -Milliseconds 600
    $t = Titre
    for ($r = 0; $r -lt 3 -and $t -eq $prec; $r++) { RevenirArbre; Touche "{DOWN}"; Start-Sleep 1; $t = Titre }   # l'arbre a perdu le focus : on réessaie
    if ($t -notmatch '\((\w+) (\d+)\)$' -or $t -eq $prec) { Log "fin sur titre [$t]"; break }
    if (-not $abr) { $abr = $Matches[1] } elseif ($Matches[1] -ne $abr) { Log "autre recueil [$t]"; break }
    $code = "$($Matches[1]) $($Matches[2])"; $prec = $t; $i++
    if ($table.ContainsKey($code)) {
      $e = $table[$code]
      $avant = Copier
      if ((Norm $avant) -ne (Norm $e.avant)) { if ((Norm $avant) -eq (Norm $e.apres)) { Log "DEJA $code" } else { Log "SAUTE $code : paroles différentes du plan" } }
      else {
        Coller ($e.apres -replace "`r?`n", "`r`n")
        $apres = Copier
        if ((Norm $apres) -ne (Norm $e.apres)) { Log "ATTENTION $code : vérif paroles différente" }
        if ($e.nouveau_titre -ne $e.titre) {
          Clic 1000 223; Coller $e.nouveau_titre; Touche "{TAB}"; Start-Sleep -Milliseconds 400
        }
        $prec = Titre
        Log "OK $code -> $prec"; $faits++; $n++
      }
      RevenirArbre
    }
  }
  Touche "{UP}"; Touche "{LEFT}"; Touche "{LEFT}"; Start-Sleep 1
  Log "$abr : $faits corrigés sur $i"
}
Log "TOTAL $n"; $log.Close()
