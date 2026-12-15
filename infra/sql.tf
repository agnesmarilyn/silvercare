# Stage 2 database: the free Azure SQL Database offer. Sign-in is Microsoft
# Entra only, so no SQL password exists anywhere. The website signs in with its
# own managed identity (see main.tf).
locals {
  sql_database_name = "silvercare"
}

resource "azurerm_mssql_server" "main" {
  #checkov:skip=CKV_AZURE_23:No log destination exists yet; monitoring is not provisioned
  #checkov:skip=CKV_AZURE_24:Auditing is off, so there is no retention to set
  #checkov:skip=CKV_AZURE_113:The free plan cannot join a private network, so the public endpoint is needed
  #checkov:skip=CKV2_AZURE_2:Vulnerability assessment needs a storage account; fictional data only
  #checkov:skip=CKV2_AZURE_45:A private endpoint needs a private network, which the free plan cannot join
  name                          = "sql-silvercare-${random_string.suffix.result}"
  resource_group_name           = data.azurerm_resource_group.main.name
  location                      = data.azurerm_resource_group.main.location
  version                       = "12.0"
  minimum_tls_version           = "1.2"
  public_network_access_enabled = true

  azuread_administrator {
    login_username              = var.sql_admin_login
    object_id                   = var.sql_admin_object_id
    azuread_authentication_only = true
  }

  lifecycle {
    # Deleting the server deletes the database in it.
    prevent_destroy = true
  }
}

# Lets Azure services, including the website, reach the server. Its address
# changes on the free plan, so sign-in is the protection, not the firewall.
resource "azurerm_mssql_firewall_rule" "azure_services" {
  #checkov:skip=CKV2_AZURE_34:The website's address is not fixed on the free plan, so Azure services must be allowed
  name             = "AllowAzureServices"
  server_id        = azurerm_mssql_server.main.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

# useFreeLimit with AutoPause means the database pauses when the monthly free
# allowance runs out, so it can never be billed. "BillOverUsage" would charge
# and cannot be undone, so it must never be used here.
resource "azapi_resource" "sql_database" {
  type      = "Microsoft.Sql/servers/databases@2023-08-01"
  name      = local.sql_database_name
  parent_id = azurerm_mssql_server.main.id
  location  = data.azurerm_resource_group.main.location

  body = {
    sku = {
      name     = "GP_S_Gen5"
      tier     = "GeneralPurpose"
      family   = "Gen5"
      capacity = 2
    }
    properties = {
      createMode                       = "Default"
      maxSizeBytes                     = 34359738368
      requestedBackupStorageRedundancy = "Local"
      useFreeLimit                     = true
      freeLimitExhaustionBehavior      = "AutoPause"
    }
  }

  lifecycle {
    # Replacing it would delete the data, so a person must decide that.
    prevent_destroy = true
  }
}
