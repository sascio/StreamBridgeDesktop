# Sign the final MSI using an explicitly configured exportable PFX. This does not
# sign PE files inside the MSI; see RELEASE-SIGNING-AUDIT.md before distribution.
$ErrorActionPreference = 'Stop'
$mode = $env:STREAMBRIDGE_WINDOWS_SIGNING_ENABLED
if ([string]::IsNullOrWhiteSpace($mode)) { $mode = 'false' }
if ($mode -eq 'false') { Write-Host 'Windows MSI signing disabled; MSI remains unsigned.'; exit 0 }
if ($mode -ne 'true') { throw 'STREAMBRIDGE_WINDOWS_SIGNING_ENABLED must be true or false.' }
foreach ($name in @('STREAMBRIDGE_WINDOWS_PFX_BASE64', 'STREAMBRIDGE_WINDOWS_PFX_PASSWORD', 'STREAMBRIDGE_WINDOWS_CERT_SHA256', 'STREAMBRIDGE_WINDOWS_TIMESTAMP_URL')) {
    if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name))) { throw "Windows signing enabled but $name is missing." }
}
if ($env:STREAMBRIDGE_WINDOWS_TIMESTAMP_URL -notmatch '^https://[^\s]+$') { throw 'Timestamp URL must be HTTPS.' }
$expected = $env:STREAMBRIDGE_WINDOWS_CERT_SHA256.Replace(':', '').ToUpperInvariant()
if ($expected -notmatch '^[0-9A-F]{64}$') { throw 'Windows certificate fingerprint must be SHA-256 hex.' }
$msi = Join-Path $env:GITHUB_WORKSPACE "composeApp\build\compose\release-msis\StreamBridge-Desktop-Windows-x64-$env:RELEASE_VERSION.msi"
if (!(Test-Path -LiteralPath $msi -PathType Leaf)) { throw 'Expected Windows MSI is missing.' }
$tool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" -ErrorAction Stop | Sort-Object FullName -Descending | Select-Object -First 1
$pfxPath = Join-Path $env:RUNNER_TEMP ("streambridge-" + [guid]::NewGuid().ToString() + '.pfx')
$store = [System.Security.Cryptography.X509Certificates.X509Store]::new('My', 'CurrentUser')
$added = $false
$cert = $null
try {
    [System.IO.File]::WriteAllBytes($pfxPath, [Convert]::FromBase64String($env:STREAMBRIDGE_WINDOWS_PFX_BASE64))
    $cert = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new($pfxPath, $env:STREAMBRIDGE_WINDOWS_PFX_PASSWORD, [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::UserKeySet)
    if (!$cert.HasPrivateKey -or $cert.GetCertHashString('SHA256') -ne $expected) { throw 'Certificate fingerprint or private key is invalid.' }
    if ($cert.NotBefore -gt (Get-Date) -or $cert.NotAfter -lt (Get-Date)) { throw 'Signing certificate is not currently valid.' }
    $eku = @($cert.EnhancedKeyUsageList | Where-Object { $_.ObjectId.Value -eq '1.3.6.1.5.5.7.3.3' })
    if ($eku.Count -eq 0) { throw 'Signing certificate lacks the code-signing EKU.' }
    $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
    if (@($store.Certificates | Where-Object { $_.Thumbprint -eq $cert.Thumbprint }).Count -ne 0) { throw 'Certificate already exists in runner store; refusing to modify it.' }
    $store.Add($cert)
    $added = $true
    & $tool.FullName sign /sha1 $cert.Thumbprint /s My /fd SHA256 /tr $env:STREAMBRIDGE_WINDOWS_TIMESTAMP_URL /td SHA256 $msi
    if ($LASTEXITCODE -ne 0) { throw 'Authenticode signing failed.' }
    & $tool.FullName verify /pa /all /v $msi
    if ($LASTEXITCODE -ne 0) { throw 'Authenticode verification failed.' }
    $signature = Get-AuthenticodeSignature -LiteralPath $msi
    if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate -or $signature.SignerCertificate.GetCertHashString('SHA256') -ne $expected) { throw 'MSI signer or timestamp verification failed.' }
    Write-Host 'Final MSI Authenticode signature and timestamp verified.'
} finally {
    if ($added -and $null -ne $cert) { $store.Remove($cert) }
    $store.Close()
    if ($null -ne $cert) { $cert.Dispose() }
    Remove-Item -LiteralPath $pfxPath -Force -ErrorAction SilentlyContinue
}
