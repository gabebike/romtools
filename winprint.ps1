# winprint.ps1 - Captura una ventana por TITULO con PrintWindow.
#
# wins.ps1 usa CopyFromScreen, que captura lo que haya ENCIMA de la ventana.
# Con otras ventanas abiertas (un reproductor de video, por ejemplo) sale lo
# que tapa el juego. PrintWindow con PW_RENDERFULLCONTENT (0x2) le pide a la
# ventana que se dibuje a si misma, y sale el juego aunque este tapado.
param(
  [string]$TitleMatch = "Smash Tennis clone",
  [string]$OutDir     = "shots_print",
  [int]$W             = 0,
  [int]$H             = 0
)
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class PW {
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr p);
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  public static List<IntPtr> All() {
    var res = new List<IntPtr>();
    EnumWindows(delegate(IntPtr h, IntPtr p) {
      if (IsWindowVisible(h)) res.Add(h);
      return true;
    }, IntPtr.Zero);
    return res;
  }
  public static string Title(IntPtr h) {
    var sb = new StringBuilder(512); GetWindowText(h, sb, 512); return sb.ToString();
  }
}
"@ -ErrorAction SilentlyContinue

$i = 0
foreach ($h in [PW]::All()) {
  $t = [PW]::Title($h)
  if ($t -notlike "*$TitleMatch*") { continue }
  $r = New-Object PW+RECT
  [void][PW]::GetWindowRect($h, [ref]$r)
  $ww = $r.R - $r.L; $hh = $r.B - $r.T
  if ($ww -lt 40 -or $hh -lt 40) { continue }
  $bmp = New-Object System.Drawing.Bitmap $ww, $hh
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  [void][PW]::PrintWindow($h, $hdc, 2)
  $g.ReleaseHdc($hdc)
  $g.Dispose()
  $safe = ($t -replace '[^A-Za-z0-9]', '_')
  $f = Join-Path $OutDir ("p{0}_{1}.png" -f $i, $safe)
  $bmp.Save($f, [System.Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()
  Write-Output "  '$t' ${ww}x${hh} -> $f"
  $i++
}
if ($i -eq 0) { Write-Output "ninguna ventana con titulo que contenga '$TitleMatch'" }