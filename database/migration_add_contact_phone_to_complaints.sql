-- ---------------------------------------------------------------------
-- FixNear Migration: Add Contact Phone, Call Consent & Landmark to Complaints
-- Description:
--   1. Adds `contact_phone` VARCHAR(20) DEFAULT NULL to complaints table
--      to store normalized Indian mobile numbers (+91XXXXXXXXXX).
--   2. Adds `call_consent` TINYINT(1) NOT NULL DEFAULT 0 to record reporter
--      consent for staff phone calls.
--   3. Adds `landmark` VARCHAR(255) DEFAULT NULL for optional verbal
--      address/direction details.
-- ---------------------------------------------------------------------

ALTER TABLE `complaints`
  ADD COLUMN `contact_phone` VARCHAR(20) DEFAULT NULL AFTER `location_text`,
  ADD COLUMN `call_consent` TINYINT(1) NOT NULL DEFAULT 0 AFTER `contact_phone`,
  ADD COLUMN `landmark` VARCHAR(255) DEFAULT NULL AFTER `call_consent`;

