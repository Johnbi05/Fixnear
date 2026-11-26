-- ---------------------------------------------------------------------
-- FixNear Migration: Lowercase Emails & Unique Case-Insensitive Index
-- Description:
--   1. Trims and lowercases all stored user email addresses.
--   2. Enforces unique index on lowercase email to prevent case-variance duplicates.
-- ---------------------------------------------------------------------

-- 1. Standardize existing email addresses to trimmed lowercase
UPDATE `users`
SET `email` = LOWER(TRIM(`email`))
WHERE `email` IS NOT NULL;

-- 2. Ensure case-insensitive uniqueness (MySQL default collation utf8mb4_unicode_ci is case-insensitive;
--    we ensure the unique index exists).
-- For MySQL:
-- ALTER TABLE `users` MODIFY COLUMN `email` VARCHAR(150) NOT NULL;
-- CREATE UNIQUE INDEX `idx_users_email_unique` ON `users` (`email`);

-- For SQLite compatibility:
CREATE UNIQUE INDEX IF NOT EXISTS `idx_users_email_lower` ON `users` (`email`);

