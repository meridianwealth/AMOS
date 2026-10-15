$d = Join-Path $PSScriptRoot 'census'
New-Item -ItemType Directory -Force $d | Out-Null
$t = '{"enabled": true}'
$f = '{"enabled": false}'
$t | Out-File (Join-Path $d 'ps51_redirect_gt_true.json')      # stand-in for '>' (same as Out-File)
$t > (Join-Path $d 'ps51_gt_true.json')
$t | Out-File (Join-Path $d 'ps51_outfile_default_true.json')
$t | Set-Content (Join-Path $d 'ps51_setcontent_default_true.json')
$t | Set-Content -Encoding utf8 (Join-Path $d 'ps51_setcontent_utf8_true.json')
$t | Set-Content -Encoding unicode (Join-Path $d 'ps51_setcontent_unicode_true.json')
$t | Set-Content -Encoding ascii (Join-Path $d 'ps51_setcontent_ascii_true.json')
$t | Out-File -Encoding utf8 (Join-Path $d 'ps51_outfile_utf8_true.json')
$t | Out-File -Encoding ascii (Join-Path $d 'ps51_outfile_ascii_true.json')
$t | Add-Content (Join-Path $d 'ps51_addcontent_new_true.json')
[IO.File]::WriteAllText((Join-Path $d 'ps51_writealltext_true.json'), $t)
@{enabled=$true} | ConvertTo-Json | Set-Content (Join-Path $d 'ps51_convertto_setcontent_true.json')
@{enabled=$true} | ConvertTo-Json > (Join-Path $d 'ps51_convertto_gt_true.json')
@{enabled=$true} | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $d 'ps51_convertto_setcontent_utf8_true.json')
$f > (Join-Path $d 'ps51_gt_false.json')
$f | Set-Content (Join-Path $d 'ps51_setcontent_default_false.json')
$f | Set-Content -Encoding utf8 (Join-Path $d 'ps51_setcontent_utf8_false.json')
'{"enabled": "true"}' | Set-Content (Join-Path $d 'ps51_setcontent_stringtrue.json')
# common PS trap: $true inside a double-quoted here-string expands to True
"{`"enabled`": $true}" | Set-Content (Join-Path $d 'ps51_interp_dollartrue.json')
"{`"enabled`": $false}" | Set-Content (Join-Path $d 'ps51_interp_dollarfalse.json')
# remove the stand-in duplicate
Remove-Item (Join-Path $d 'ps51_redirect_gt_true.json')
