plugin "terraform" {
  enabled = true
  preset  = "recommended"
}

# Installed by scripts/install-tools.sh, which pins the version.
plugin "azurerm" {
  enabled = true
}
