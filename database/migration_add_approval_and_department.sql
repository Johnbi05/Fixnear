-- =====================================================================
-- FixNear Migration: Add approval_status and department to users table
-- =====================================================================

USE `fixnear_db`;

-- Add approval_status column if it does not already exist
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS 
  WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'users' 
    AND COLUMN_NAME = 'approval_status'
);

SET @sql_stmt = IF(
  @col_exists = 0,
  "ALTER TABLE `users` ADD COLUMN `approval_status` ENUM('approved', 'pending', 'rejected') NOT NULL DEFAULT 'approved' AFTER `role`",
  "SELECT 'Column approval_status already exists' AS info"
);
PREPARE stmt FROM @sql_stmt;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add department column if it does not already exist
SET @col_exists_dept = (
  SELECT COUNT(*) FROM information_schema.COLUMNS 
  WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'users' 
    AND COLUMN_NAME = 'department'
);

SET @sql_stmt_dept = IF(
  @col_exists_dept = 0,
  "ALTER TABLE `users` ADD COLUMN `department` VARCHAR(100) DEFAULT NULL AFTER `approval_status`",
  "SELECT 'Column department already exists' AS info"
);
PREPARE stmt_dept FROM @sql_stmt_dept;
EXECUTE stmt_dept;
DEALLOCATE PREPARE stmt_dept;

-- Add index on approval_status
SET @idx_exists = (
  SELECT COUNT(*) FROM information_schema.STATISTICS 
  WHERE TABLE_SCHEMA = DATABASE() 
    AND TABLE_NAME = 'users' 
    AND INDEX_NAME = 'idx_users_approval'
);

SET @sql_stmt_idx = IF(
  @idx_exists = 0,
  "ALTER TABLE `users` ADD INDEX `idx_users_approval` (`approval_status`)",
  "SELECT 'Index idx_users_approval already exists' AS info"
);
PREPARE stmt_idx FROM @sql_stmt_idx;
EXECUTE stmt_idx;
DEALLOCATE PREPARE stmt_idx;

