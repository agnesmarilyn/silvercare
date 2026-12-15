# Holds the key that signs the website's sign-in sessions. Terraform never sees
# the key itself: the owner stores it in the vault by hand (see
# docs/stage2-database-setup.md), so it is not in the Terraform records.
#
# Access uses access policies, not Azure roles, because the pipeline may only
# change one resource group and so cannot create role assignments.
data "azurerm_client_config" "current" {}

resource "azurerm_key_vault" "main" {
  #checkov:skip=CKV_AZURE_110:Purge protection cannot be undone and would block reusing the name; the data is a replaceable session key
  #checkov:skip=CKV_AZURE_42:Same reason as CKV_AZURE_110; soft delete is on for 7 days
  #checkov:skip=CKV2_AZURE_32:A private endpoint needs a private network, which the free plan cannot join
  #checkov:skip=CKV_AZURE_189:The free web plan has no fixed address, so the vault must accept public requests; sign-in is the protection
  #checkov:skip=CKV_AZURE_109:The free web plan has no fixed address, so a firewall allow-list is not possible
  name                       = "kv-silvercare-${random_string.suffix.result}"
  resource_group_name        = data.azurerm_resource_group.main.name
  location                   = data.azurerm_resource_group.main.location
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  soft_delete_retention_days = 7
  purge_protection_enabled   = false

  # Role-based access is off on purpose; see the note at the top of this file.
  rbac_authorization_enabled = false

  network_acls {
    default_action = "Allow"
    bypass         = "AzureServices"
  }

  lifecycle {
    prevent_destroy = true
  }
}

# The website's own identity may read secrets, nothing else.
resource "azurerm_key_vault_access_policy" "website" {
  key_vault_id       = azurerm_key_vault.main.id
  tenant_id          = data.azurerm_client_config.current.tenant_id
  object_id          = azurerm_linux_web_app.main.identity[0].principal_id
  secret_permissions = ["Get"]
}

# The owner stores and rotates the session key. This is the same person as the
# SQL administrator, so the same pipeline variable is used.
resource "azurerm_key_vault_access_policy" "owner" {
  key_vault_id       = azurerm_key_vault.main.id
  tenant_id          = data.azurerm_client_config.current.tenant_id
  object_id          = var.sql_admin_object_id
  secret_permissions = ["Get", "List", "Set", "Delete", "Recover"]
}
