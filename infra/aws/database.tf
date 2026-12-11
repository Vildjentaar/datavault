# Dataset metadata: owner_id partition key (Entra tid:oid), dataset_id sort key (UUID).
resource "aws_dynamodb_table" "datasets" {
  name           = local.dataset_table_name
  billing_mode   = "PROVISIONED"
  read_capacity  = 1
  write_capacity = 1

  hash_key  = "owner_id"
  range_key = "dataset_id"

  attribute {
    name = "owner_id"
    type = "S"
  }

  attribute {
    name = "dataset_id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  tags = {
    Name = local.dataset_table_name
  }
}
