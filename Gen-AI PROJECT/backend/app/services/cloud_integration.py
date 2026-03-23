def generate_terraform_config(scenario: dict, provider: str, region: str) -> str:
    config = scenario["config"]
    instance_type = config["instance_type"]
    replicas = config["replicas"]

    provider_key = provider.lower()
    if provider_key == "aws":
        return f'''terraform {{
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
  }}
}}

provider "aws" {{
  region = "{region}"
}}

resource "aws_instance" "cloudtwin_nodes" {{
  count         = {replicas}
  ami           = "ami-053b0d53c279acc90"
  instance_type = "{instance_type}"
  tags = {{
    Name = "cloudtwin-node-${{count.index}}"
  }}
}}
'''

    if provider_key == "gcp":
        return f'''# GCP deployment template
provider "google" {{
  region = "{region}"
}}
# Configure {replicas} VM instances of {instance_type}
'''

    return f'''# Azure deployment template
provider "azurerm" {{
  features {{}}
}}
# Configure {replicas} VM instances of {instance_type} in {region}
'''
