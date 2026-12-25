terraform {
  cloud {
    organization = "ravikiran-cloudai"

    workspaces {
      project = "DataNexus-AI"
      name    = "datanexus-ai-dev"
    }
  }
}