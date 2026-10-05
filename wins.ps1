# wins.ps1 - Enumera TODAS las ventanas de un proceso y captura cada una
param(
  [string]$ProcName = "bsnes-accuracy",
  [string]$OutDir  = "shots",
  [switch]$BringToFront
)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class Win {
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr p);
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  public static List<IntPtr> List(uint target) {
    var res = new List<IntPtr>();
    EnumWindows(delegate(IntPtr h, IntPtr p) {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == target && IsWindowVisible(h)) res.Add(h);
      return true;
    }, IntPtr.Zero);
    return res;
  }
  public static string Title(IntPtr h) {
    var sb = new StringBuilder(512); GetWindowText(h, sb, 512); return sb.ToString();
  }
}
"@ -ErrorAction SilentlyContinue

$p = Get-Process -Name $ProcName -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output "proceso $ProcName no encontrado"; exit 1 }
Write-Output "proceso: $($p.Id)  respondiendo: $($p.Responding)"

$hs = [Win]::List([uint32]$p.Id)
Write-Output "ventanas visibles: $($hs.Count)"
$i = 0
foreach ($h in $hs) {
  $t = [Win]::Title($h)
  $r = New-Object Win+RECT
  [void][Win]::GetWindowRect($h, [ref]$r)
  $w = $r.R - $r.L; $ht = $r.B - $r.T
  Write-Output "  [$i] '$t'  ${w}x${ht}  en ($($r.L),$($r.T))"
  if ($w -gt 40 -and $ht -gt 40) {
    if ($BringToFront) {
      [void][Win]::ShowWindow($h, 9)      # SW_RESTORE
      [void][Win]::SetForegroundWindow($h)
      Start-Sleep -Milliseconds 500
      [void][Win]::GetWindowRect($h, [ref]$r)
      $w = $r.R - $r.L; $ht = $r.B - $r.T
    }
    $bmp = New-Object System.Drawing.Bitmap $w, $ht
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
    $safe = ($t -replace '[^A-Za-z0-9]', '_')
    $f = Join-Path $OutDir "w${i}_${safe}.png"
    $bmp.Save($f, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Output "        -> $f"
  }
  $i++
}