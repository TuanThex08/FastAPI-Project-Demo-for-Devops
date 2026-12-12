terraform {
    required_version = ">= 1.5.0"
    required_providers {
        aws = {
            source = "hashicorp/aws"
            version = "~> 5.0"
        }
    }
    backend "s3" {
    bucket =  "devopstu-tfstate-tuanthex-2026"
    key = "terraform.tfstate"
    region = "ap-southeast-2"
    use_lockfile = true
}
}
