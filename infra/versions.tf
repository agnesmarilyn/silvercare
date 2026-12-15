terraform {
  required_version = "~> 1.17"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
    # The free Azure SQL offer is not exposed by the azurerm provider, so the
    # database alone is created through the Azure API directly.
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.14"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }

  # The storage account name is supplied by the pipeline at "terraform init".
  backend "azurerm" {
    container_name   = "tfstate"
    key              = "gen-capstone.tfstate"
    use_azuread_auth = true
  }
}

provider "azurerm" {
  features {}

  # The pipeline may only change one resource group, so it cannot register
  # Azure services for the whole subscription. bootstrap.ps1 does that.
  resource_provider_registrations = "none"
}

provider "azapi" {}
