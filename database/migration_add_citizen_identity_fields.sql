-- =====================================================================
-- FixNear Migration: Add citizen identity verification fields to users
-- Non-destructive migration: existing user records retain NULL values.
-- Stores only id_type, salted bcrypt hash (id_number_hash), and masked
-- last 4 characters (id_last4). Full ID numbers are never stored in
-- plain text.
-- =====================================================================

USE `fixnear_db`;

-- Add id_type column if it does not already exist
SET @col_exists_id_type = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'users'
    AND COLUMN_NAME = 'id_type'
);

SET @sql_stmt = IF(
  @col_exists_id_type = 0,
  "ALTER TABLE `users` ADD COLUMN `id_type` VARCHAR(20) DEFAULT NULL AFTER `department`",
  "SELECT 'Column id_type already exists' AS info"
);
PREPARE stmt FROM @sql_stmt;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add id_number_hash column if it does not already exist
SET @col_exists_id_hash = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'users'
    AND COLUMN_NAME = 'id_number_hash'
);

SET @sql_stmt = IF(
  @col_exists_id_hash = 0,
  "ALTER TABLE `users` ADD COLUMN `id_number_hash` VARCHAR(255) DEFAULT NULL AFTER `id_type`",
  "SELECT 'Column id_number_hash already exists' AS info"
);
PREPARE stmt FROM @sql_stmt;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add id_last4 column if it does not already exist
SET @col_exists_id_last4 = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'users'
    AND COLUMN_NAME = 'id_last4'
);

SET @sql_stmt = IF(
  @col_exists_id_last4 = 0,
  "ALTER TABLE `users` ADD COLUMN `id_last4` VARCHAR(4) DEFAULT NULL AFTER `id_number_hash`",
  "SELECT 'Column id_last4 already exists' AS info"
);
PREPARE stmt FROM @sql_stmt;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
