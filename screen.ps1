# screen.ps1 - Captura la pantalla del escritorio a PNG
param(
  [string]$Out = "shot.png",
  [string]$Window = ""
)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$x = 0; $y = 0; $w = 0; $h = 0
if ($Window -ne "") {
  $procs = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Window*" -and $_.MainWindowHandle -ne 0 }
  if ($procs) {
    $p = $procs[0]
    Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
"@ -ErrorAction SilentlyContinue
    [void][W2]::SetForegroundWindow($p.MainWindowHandle)
    Start-Sleep -Milliseconds 400
    $r = New-Object W2+RECT
    [void][W2]::GetWindowRect($p.MainWindowHandle, [ref]$r)
    $x = $r.L; $y = $r.T
    $w = $r.R - $r.L; $h = $r.B - $r.T
  }
}
if ($w -le 0) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $x = $b.X; $y = $b.Y; $w = $b.Width; $h = $b.Height
}

$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($x, $y, 0, 0, $bmp.Size)
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "guardada: $Out  ($w x $h)"