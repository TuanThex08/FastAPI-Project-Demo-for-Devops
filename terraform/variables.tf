variable "project_name" {
  description = "devopsTu"
  type        = string
  default     = "devopsTu"
}
variable "aws_region" {
  description = "Region to deploy"
  type        = string
  default     = "ap-southeast-2"
}
variable "vpc_cidr" {
  description = "Dai ip cua vpc"
  type        = string
  default     = "10.0.0.0/16"
}
variable "az_count" {
  description = "so az cua dai subnet"
  type        = number
  default     = 2
  validation {
    condition     = var.az_count >= 1 && var.az_count <= 3
    error_message = "az_count phai nam trong khoang tu 1 den 3"

  }

}
variable "group" {
  description = "Map of IAM group name to list of IAM user names that belong to it"
  type        = map(list(string))
  default = {
    grp1 = ["user1", "user2", "user3", "user4", "user5", "user6", "user7", "user8", "user9", "user10"]
    grp2 = ["user11", "user12", "user13", "user14", "user15", "user16", "user17", "user18", "user19"]
  }
}
variable "group_policy_arns" {
  description = "Map of IAM group name to list of managed policy ARNs to attach"
  type        = map(list(string))
  default = {
    grp1 = ["arn:aws:iam::aws:policy/IAMUserChangePassword"]
    grp2 = ["arn:aws:iam::aws:policy/AdministratorAccess-Amplify"]
  }
}
variable "enable_nat_gateway" {
  description = "Tao NAT Gateway cho private subnet. KHONG free tier (~43 USD/thang) - chi bat khi can"
  type        = bool
  default     = false
}
variable "budget_alert_email" {
  description = "Email nhan canh bao chi phi AWS. De trong = khong tao budget"
  type        = string
  default     = ""
}
variable "budget_limit_usd" {
  description = "Nguong chi phi moi thang (USD) de canh bao"
  type        = string
  default     = "1.0"
}
