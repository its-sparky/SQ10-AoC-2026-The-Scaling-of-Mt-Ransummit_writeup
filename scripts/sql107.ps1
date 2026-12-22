$ErrorActionPreference = 'Continue'
$out = 'C:\Windows\Temp\sql107.out.txt'
function W($s) { Add-Content -Path $out -Value $s }
Set-Content -Path $out -Value ("START " + (Get-Date).ToString('s') + " whoami=" + (whoami))
Add-Type -AssemblyName System.Data
$master = 'Server=192.168.140.43,1433;Database=master;Integrated Security=SSPI;TrustServerCertificate=True;Connect Timeout=10;Application Name=sql107'
function Q($label, $sql) {
  W ("=== SQL " + $label + " ===")
  try {
    $c = New-Object System.Data.SqlClient.SqlConnection $master
    $c.Open()
    $cm = $c.CreateCommand()
    $cm.CommandText = $sql
    $cm.CommandTimeout = 180
    $rd = $cm.ExecuteReader()
    while ($rd.Read()) {
      $vals = @()
      for ($i = 0; $i -lt $rd.FieldCount; $i++) {
        if ($rd.IsDBNull($i)) { $vals += 'NULL' } else { $vals += [string]$rd.GetValue($i) }
      }
      W ($vals -join ' | ')
    }
    $rd.Close()
    $c.Close()
  } catch { W ("SQLERR " + $_.Exception.Message) }
}
Q 'restore' "RESTORE DATABASE KeyEscrow FROM DISK = N'C:\ProgramData\Summit\bearcopy\Desktop\Blizzard Bear\keyescrow.bak' WITH MOVE N'KeyEscrow' TO N'C:\Program Files\Microsoft SQL Server\MSSQL15.MSSQLSERVER\MSSQL\DATA\KeyEscrow.mdf', MOVE N'KeyEscrow_log' TO N'C:\Program Files\Microsoft SQL Server\MSSQL15.MSSQLSERVER\MSSQL\DATA\KeyEscrow_log.ldf', REPLACE"
Q 'dbstate' "SELECT name, state_desc FROM sys.databases WHERE name = 'KeyEscrow'"
Q 'tables' "SELECT TABLE_SCHEMA, TABLE_NAME FROM KeyEscrow.INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'"
Q 'kek' "SELECT * FROM KeyEscrow.dbo.CustodyKEK"
W 'SQL107_WORKER_DONE'
