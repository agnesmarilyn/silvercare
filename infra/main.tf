# Created by bootstrap.ps1, so the pipeline can only make changes inside it.
data "azurerm_resource_group" "main" {
  name = "rg-gen-capstone"
}

# Web app names are shared across all of Azure, so add something unique.
resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

resource "azurerm_service_plan" "main" {
  #checkov:skip=CKV_AZURE_211:The free plan is deliberate for stage 1 of a student proof of concept
  #checkov:skip=CKV_AZURE_212:The free plan runs a single instance
  #checkov:skip=CKV_AZURE_225:Zone redundancy needs a paid plan
  name                = "asp-gen-capstone"
  resource_group_name = data.azurerm_resource_group.main.name
  location            = data.azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = "F1"
}

# Automatic restart rules are more than this proof of concept needs.
# tflint-ignore: azurerm_app_service_missing_auto_heal_setting
resource "azurerm_linux_web_app" "main" {
  #checkov:skip=CKV_AZURE_13:The site is public; its own login arrives in stage 2
  #checkov:skip=CKV_AZURE_17:Visitors use ordinary browsers without client certificates
  #checkov:skip=CKV_AZURE_88:The site stores no files
  #checkov:skip=CKV_AZURE_213:Health checks need a paid plan; they arrive in stage 2
  #checkov:skip=CKV_AZURE_214:Always On needs a paid plan
  #checkov:skip=CKV_AZURE_222:The site must be reachable by the public
  name                = "app-silvercare-${random_string.suffix.result}"
  resource_group_name = data.azurerm_resource_group.main.name
  location            = data.azurerm_resource_group.main.location
  service_plan_id     = azurerm_service_plan.main.id
  https_only          = true

  # Deployments sign in through Azure, never with publishing passwords.
  ftp_publish_basic_authentication_enabled       = false
  webdeploy_publish_basic_authentication_enabled = false

  site_config {
    always_on           = false # Not available on the free plan.
    ftps_state          = "Disabled"
    http2_enabled       = true
    minimum_tls_version = "1.2"

    # The site runs from a container image in our own registry. It pulls with
    # its managed identity (the AcrPull role, see registry.tf), so no registry
    # password exists. The image's own start command runs gunicorn.
    container_registry_use_managed_identity = true

    application_stack {
      docker_image_name   = "silvercare:${var.image_tag}"
      docker_registry_url = "https://${azurerm_container_registry.main.login_server}"
    }
  }

  # Gives the site its own Azure account, so it never needs a stored password.
  identity {
    type = "SystemAssigned"
  }

  logs {
    detailed_error_messages = true
    failed_request_tracing  = true

    http_logs {
      file_system {
        retention_in_days = 7
        retention_in_mb   = 35
      }
    }
  }

  app_settings = {
    # The container listens on 8000 and keeps nothing between restarts.
    WEBSITES_PORT                       = "8000"
    WEBSITES_ENABLE_APP_SERVICE_STORAGE = "false"

    SILVERCARE_SQL_SERVER   = azurerm_mssql_server.main.fully_qualified_domain_name
    SILVERCARE_SQL_DATABASE = local.sql_database_name
    SILVERCARE_SQL_AUTH     = "ActiveDirectoryMSI"

    # Azure fills this in from the vault at start-up. Until the owner stores the
    # secret, the setting stays unresolved and the site must not use it.
    SILVERCARE_SECRET_KEY = "@Microsoft.KeyVault(SecretUri=${azurerm_key_vault.main.vault_uri}secrets/session-key/)"
  }
}
