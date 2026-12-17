# Holds the website's container image (see docs/superpowers/plans/2026-12-17-containerize-website.md).
# Nothing here changes how the live site runs: the website keeps its Python
# runtime until the pipeline starts publishing an image.
#
# Access is by Azure roles, never a registry password. The pipeline may only
# change one resource group and so cannot create role assignments, so the owner
# makes these two by hand, once, after this is deployed:
#   AcrPull on this registry for the website's managed identity (app_principal_id)
#   AcrPush on this registry for the pipeline's service principal
# The admin user stays off: it is one shared password.
resource "azurerm_container_registry" "main" {
  #checkov:skip=CKV_AZURE_163:Image scanning needs Microsoft Defender, which costs extra; the pipeline builds from this repository's own code
  #checkov:skip=CKV_AZURE_164:Signed images need the Premium plan
  #checkov:skip=CKV_AZURE_165:Geo-replication needs the Premium plan; one region is enough for a demo
  #checkov:skip=CKV_AZURE_166:Image quarantine needs the Premium plan
  #checkov:skip=CKV_AZURE_167:Automatic clean-up of untagged images needs the Premium plan
  #checkov:skip=CKV_AZURE_233:Zone redundancy needs the Premium plan
  #checkov:skip=CKV_AZURE_237:Dedicated data endpoints need the Premium plan
  #checkov:skip=CKV_AZURE_139:Closing the public endpoint needs the Premium plan; sign-in with Azure roles is the protection
  name                          = "acrsilvercare${random_string.suffix.result}"
  resource_group_name           = data.azurerm_resource_group.main.name
  location                      = data.azurerm_resource_group.main.location
  sku                           = "Basic"
  admin_enabled                 = false
  public_network_access_enabled = true
}
