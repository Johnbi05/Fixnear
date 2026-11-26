-- ---------------------------------------------------------------------
-- FixNear Migration: Deduplicate Notifications & Add Unique Event Key
-- Description:
--   1. Deduplicates existing notifications table, keeping the oldest (lowest id).
--   2. Adds `event_key` VARCHAR(120) column.
--   3. Backfills existing notifications with a unique deterministic event key.
--   4. Creates a UNIQUE index on `event_key` so repeat notification events
--      are automatically prevented at the database engine level.
-- ---------------------------------------------------------------------

-- 1. Deduplicate existing notifications keeping the oldest record
DELETE FROM `notifications`
WHERE `id` NOT IN (
    SELECT `min_id` FROM (
        SELECT MIN(`id`) AS `min_id`
        FROM `notifications`
        GROUP BY `user_id`, COALESCE(`complaint_id`, 0), `message`
    ) AS `keep_rows`
);

-- 2. Add event_key column to notifications table
ALTER TABLE `notifications` ADD COLUMN `event_key` VARCHAR(120) DEFAULT NULL;

-- 3. Backfill legacy notifications with unique keys
UPDATE `notifications`
SET `event_key` = CONCAT('legacy:', `id`)
WHERE `event_key` IS NULL;

-- 4. Create UNIQUE index on event_key
CREATE UNIQUE INDEX `uq_notif_event_key` ON `notifications` (`event_key`);

