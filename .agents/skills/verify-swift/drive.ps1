# Drives the real Swift window on Windows with mouse and key messages, and answers the system's file
# dialogs. It works behind a locked screen and touches no other window. SKILL.md lists the steps.
param([string]$Exe,[string]$AppArgs,[string]$Steps)
Add-Type @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class W {
 public delegate bool P(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumWindows(P p, IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, P p, IntPtr l);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern int GetDlgCtrlID(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr h, int id);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, string l);
 public struct PT { public int X; public int Y; }
 [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref PT p);
 public static int[] Origin(IntPtr h){var p=new PT();ClientToScreen(h,ref p);return new int[]{p.X,p.Y};}
 public static string Cls(IntPtr h){var s=new StringBuilder(200);GetClassName(h,s,200);return s.ToString();}
 public static string Txt(IntPtr h){var s=new StringBuilder(400);GetWindowText(h,s,400);return s.ToString();}
 public static List<IntPtr> Tops(uint pid){var r=new List<IntPtr>();EnumWindows((h,l)=>{uint p;GetWindowThreadProcessId(h,out p);if(p==pid&&IsWindowVisible(h))r.Add(h);return true;},IntPtr.Zero);return r;}
 public static List<IntPtr> Kids(IntPtr t){var r=new List<IntPtr>();EnumChildWindows(t,(h,l)=>{r.Add(h);return true;},IntPtr.Zero);return r;}
}
'@
$p = Start-Process -FilePath (Resolve-Path $Exe) -ArgumentList $AppArgs -PassThru
$main = [IntPtr]::Zero
for($i=0;$i -lt 100 -and $main -eq [IntPtr]::Zero;$i++){ Start-Sleep -Milliseconds 100; foreach($h in [W]::Tops($p.Id)){ if([W]::Txt($h) -like '*Swift'){ $main=$h } } }
Start-Sleep -Milliseconds 1500
function XY($x,$y){ [IntPtr](([int]$y -shl 16) -bor ([int]$x -band 0xffff)) }
$btn = 0
foreach($s in $Steps.Split(';')){
 $a = $s.Trim().Split(' ',2); $r = if($a.Length -gt 1){$a[1]}else{''}; $n = $r.Split(' ')
 switch($a[0]){
  'move' { [void][W]::PostMessage($main,0x200,[IntPtr]$btn,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 60 }
  'down' { $btn=1; [void][W]::PostMessage($main,0x200,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 60; [void][W]::PostMessage($main,0x201,[IntPtr]1,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 80 }
  'click' { [void][W]::PostMessage($main,0x200,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 60; [void][W]::PostMessage($main,0x201,[IntPtr]1,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 60; [void][W]::PostMessage($main,0x202,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 620 }
  'mdown' { $btn=16; [void][W]::PostMessage($main,0x200,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 60; [void][W]::PostMessage($main,0x207,[IntPtr]16,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 60 }
  'mup' { $btn=0; [void][W]::PostMessage($main,0x208,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 120 }
  'wheel' { $o=[W]::Origin($main); [void][W]::PostMessage($main,0x200,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 40; $m=0; if($n.Length -gt 3){$m=[int]$n[3]}; $w=([long][int]$n[2] -shl 16) -bor $m; [void][W]::PostMessage($main,0x20A,[IntPtr]$w,(XY ([int]$n[0]+$o[0]) ([int]$n[1]+$o[1]))); Start-Sleep -Milliseconds 40 }
  'hwheel' { $o=[W]::Origin($main); [void][W]::PostMessage($main,0x200,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 40; $w=([long][int]$n[2] -shl 16); [void][W]::PostMessage($main,0x20E,[IntPtr]$w,(XY ([int]$n[0]+$o[0]) ([int]$n[1]+$o[1]))); Start-Sleep -Milliseconds 40 }
  'up' { $btn=0; [void][W]::PostMessage($main,0x202,[IntPtr]0,(XY $n[0] $n[1])); Start-Sleep -Milliseconds 120 }
  'key' { [void][W]::PostMessage($main,0x100,[IntPtr][int]$n[0],[IntPtr]1); Start-Sleep -Milliseconds 40; [void][W]::PostMessage($main,0x101,[IntPtr][int]$n[0],[IntPtr]0xC0000001L); Start-Sleep -Milliseconds 60 }
  'type' { foreach($c in $r.ToCharArray()){ [void][W]::PostMessage($main,0x102,[IntPtr][int]$c,[IntPtr]1) } }
  'wait' { Start-Sleep -Milliseconds ([int]$n[0]) }
  'title' { "title: " + [W]::Txt($main) }
  'dialog' {
    $d=[IntPtr]::Zero; for($i=0;$i -lt 80 -and $d -eq [IntPtr]::Zero;$i++){ Start-Sleep -Milliseconds 100; foreach($h in [W]::Tops($p.Id)){ if([W]::Cls($h) -eq '#32770'){ $d=$h } } }
    if($d -eq [IntPtr]::Zero){ "no dialog"; break }
    Start-Sleep -Milliseconds 900
    "dialog: " + [W]::Txt($d)
    if($r -eq 'cancel'){ [void][W]::PostMessage([W]::GetDlgItem($d,2),0xF5,[IntPtr]0,[IntPtr]0); Start-Sleep -Milliseconds 700; break }
    $edits=@([W]::Kids($d) | ? { [W]::Cls($_) -eq 'Edit' -and [W]::IsWindowVisible($_) -and [W]::GetDlgCtrlID($_) -in 1148,1001 })
    [void][W]::SendMessage($edits[0],0xC,[IntPtr]0,$r); Start-Sleep -Milliseconds 300
    [void][W]::PostMessage([W]::GetDlgItem($d,1),0xF5,[IntPtr]0,[IntPtr]0); Start-Sleep -Milliseconds 1200 }
  'close' { [void][W]::PostMessage($main,0x10,[IntPtr]0,[IntPtr]0); Start-Sleep -Milliseconds 500 }
  'alive' { "alive: " + (-not $p.HasExited) }
 }
}
if(-not $p.WaitForExit(8000)){ "still running, ending process $($p.Id) that this script started"; Stop-Process -Id $p.Id }
