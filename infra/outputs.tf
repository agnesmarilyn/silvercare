output "app_name" {
  value = azurerm_linux_web_app.main.name
}

output "site_url" {
  value = "https://${azurerm_linux_web_app.main.default_hostname}"
}

output "sql_server_name" {
  value = azurerm_mssql_server.main.name
}

output "sql_database_name" {
  value = local.sql_database_name
}

# Needed once, by the owner, to let the website sign in to the database. See
# docs/stage2-database-setup.md.
output "app_principal_id" {
  value = azurerm_linux_web_app.main.identity[0].principal_id
}

output "key_vault_name" {
  value = azurerm_key_vault.main.name
}
