terraform {
  required_version = "~> 1.17"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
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
