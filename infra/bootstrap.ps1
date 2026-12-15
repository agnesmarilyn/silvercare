# One-time setup, run by the Azure subscription owner after "az login".
# Creates the resource group and the private storage that holds Terraform's
# records. Safe to run again.

$ErrorActionPreference = 'Stop'
$location = 'eastasia'
$group = 'rg-gen-capstone'

function Invoke-Az {
    $output = & az @args --only-show-errors
    if ($LASTEXITCODE -ne 0) { throw "This command failed: az $($args -join ' ')" }
    $output
}

$account = Invoke-Az account show --output json | Out-String | ConvertFrom-Json
Write-Host "This will set up SilverCare in: $($account.name)"
if ((Read-Host 'Type yes to continue') -ne 'yes') {
    Write-Host 'Stopped. Nothing was changed.'
    return
}

$sha = [Security.Cryptography.SHA256]::Create()
$hash = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($account.id))
$storage = 'stgencap' + [BitConverter]::ToString($hash, 0, 4).Replace('-', '').ToLower()

Write-Host 'Turning on the Azure services we need...'
foreach ($service in 'Microsoft.Web', 'Microsoft.Storage', 'Microsoft.Sql') {
    Invoke-Az provider register --namespace $service --wait | Out-Null
}

Write-Host 'Creating the resource group, or keeping the existing one...'
Invoke-Az group create --name $group --location $location --output none

Write-Host 'Creating private storage, or keeping the existing one...'
Invoke-Az storage account create --name $storage --resource-group $group --location $location `
    --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --https-only true `
    --allow-blob-public-access false --allow-shared-key-access false --output none
Invoke-Az storage account blob-service-properties update --account-name $storage `
    --resource-group $group --enable-versioning true --output none
foreach ($container in 'tfstate', 'tfplans') {
    Invoke-Az storage container-rm create --name $container --storage-account $storage `
        --resource-group $group --output none
}

# Saved plans can hold sensitive values. Thirty days is the longest an approval can wait.
$cleanup = @{
    rules = @(@{
        name       = 'delete-old-plans'
        enabled    = $true
        type       = 'Lifecycle'
        definition = @{
            filters = @{ blobTypes = @('blockBlob'); prefixMatch = @('tfplans/') }
            actions = @{
                baseBlob = @{ delete = @{ daysAfterModificationGreaterThan = 30 } }
                version  = @{ delete = @{ daysAfterCreationGreaterThan = 30 } }
            }
        }
    })
}
$cleanupFile = New-TemporaryFile
try {
    $cleanup | ConvertTo-Json -Depth 10 | Set-Content $cleanupFile
    Invoke-Az storage account management-policy create --account-name $storage `
        --resource-group $group --policy "@$cleanupFile" --output none
}
finally {
    Remove-Item $cleanupFile
}

Write-Host ''
Write-Host 'Done. Keep this line for the Azure DevOps setup:'
Write-Host "TF_STATE_ACCOUNT=$storage"
