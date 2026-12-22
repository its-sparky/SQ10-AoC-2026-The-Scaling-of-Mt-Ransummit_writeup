$ErrorActionPreference = 'Continue'
$out = 'C:\Windows\Temp\sql108.out.txt'
function W($s) { Add-Content -Path $out -Value $s }
Set-Content -Path $out -Value ("START " + (Get-Date).ToString('s') + " whoami=" + (whoami))
Add-Type -AssemblyName System.Data
$master = 'Server=192.168.140.43,1433;Database=master;Integrated Security=SSPI;TrustServerCertificate=True;Connect Timeout=10;Application Name=sql108'
function Q($label, $sql) {
  W ("=== SQL " + $label + " ===")
  try {
    $c = New-Object System.Data.SqlClient.SqlConnection $master
    $c.Open()
    $cm = $c.CreateCommand()
    $cm.CommandText = $sql
    $cm.CommandTimeout = 60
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
Q 'kek_cols' "SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM KeyEscrow.INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'CustodyKEK' ORDER BY ORDINAL_POSITION"
Q 'kek_json' "SELECT * FROM KeyEscrow.dbo.CustodyKEK FOR JSON PATH, INCLUDE_NULL_VALUES"
Q 'shard_cols' "SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM ShardDB.INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'KeyShards' ORDER BY ORDINAL_POSITION"
Q 'shards_json' "SELECT * FROM ShardDB.dbo.KeyShards FOR JSON PATH, INCLUDE_NULL_VALUES"
Q 'decrypt' "USE ShardDB; OPEN SYMMETRIC KEY SummitShardKey DECRYPTION BY PASSWORD = "[redacted]"; SELECT *, CONVERT(varchar(max), DECRYPTBYKEY(Payload), 2) AS DecryptedPayload FROM dbo.KeyShards; CLOSE SYMMETRIC KEY SummitShardKey;"
W 'SQL108_WORKER_DONE'
