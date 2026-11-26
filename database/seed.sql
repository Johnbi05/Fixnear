-- =====================================================================
-- FixNear — Seed Data (MySQL 8.0+)
-- Seed users, categories, 20 sample complaints, history, and notifications
-- =====================================================================

USE `fixnear_db`;

SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE `notifications`;
TRUNCATE TABLE `complaint_status_history`;
TRUNCATE TABLE `complaints`;
TRUNCATE TABLE `categories`;
TRUNCATE TABLE `users`;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 1. Users
-- Passwords:
-- admin@fixnear.gov.in -> Admin@123
-- vikram.roads@fixnear.gov.in -> Staff@123
-- rajesh.sharma@fixnear.gov.in -> Staff@123
-- priya.patel@fixnear.gov.in -> Staff@123
-- amit.kumar@gmail.com -> Citizen@123
-- sneha.reddy@gmail.com -> Citizen@123
-- vikram.m@gmail.com -> Citizen@123
-- ---------------------------------------------------------------------
INSERT INTO `users` (`id`, `name`, `email`, `password_hash`, `phone`, `role`, `approval_status`, `department`, `is_active`, `created_at`) VALUES
(1, 'Super Admin', 'admin@fixnear.gov.in', '$2b$12$WlEOvJHCCTUeZ9Oaa9N74OIZ8heDbcCFS5rEhuiyT6wn7ESK49PqW', '+91 98765 43210', 'admin', 'approved', 'Administration', 1, '2026-01-01 09:00:00'),
(2, 'Vikram Verma', 'vikram.roads@fixnear.gov.in', '$2b$12$QQmMoHE3tDyytMHYVlE1JOUGHXlrOxw8MWYZqF85lNFJcaeHzpGvm', '+91 98765 43211', 'staff', 'approved', 'Roads & Streetlights', 1, '2026-01-05 09:30:00'),
(3, 'Rajesh Sharma', 'rajesh.sharma@fixnear.gov.in', '$2b$12$QQmMoHE3tDyytMHYVlE1JOUGHXlrOxw8MWYZqF85lNFJcaeHzpGvm', '+91 98765 43212', 'staff', 'approved', 'Water & Drainage', 1, '2026-01-05 10:00:00'),
(4, 'Priya Patel', 'priya.patel@fixnear.gov.in', '$2b$12$QQmMoHE3tDyytMHYVlE1JOUGHXlrOxw8MWYZqF85lNFJcaeHzpGvm', '+91 98765 43213', 'staff', 'approved', 'Sanitation & Garbage', 1, '2026-01-05 10:30:00'),
(5, 'Amit Kumar', 'amit.kumar@gmail.com', '$2b$12$2EcEUkDq5oeEObtY1UZ..uQcbEb5mQUHHHft7BIb5Y4z5uqxfqN2a', '+91 98765 43214', 'citizen', 'approved', NULL, 1, '2026-01-10 11:00:00'),
(6, 'Sneha Reddy', 'sneha.reddy@gmail.com', '$2b$12$2EcEUkDq5oeEObtY1UZ..uQcbEb5mQUHHHft7BIb5Y4z5uqxfqN2a', '+91 98765 43215', 'citizen', 'approved', NULL, 1, '2026-01-12 14:20:00'),
(7, 'Vikram Malhotra', 'vikram.m@gmail.com', '$2b$12$2EcEUkDq5oeEObtY1UZ..uQcbEb5mQUHHHft7BIb5Y4z5uqxfqN2a', '+91 98765 43216', 'citizen', 'approved', NULL, 1, '2026-01-15 16:45:00');

-- ---------------------------------------------------------------------
-- 2. Categories
-- ---------------------------------------------------------------------
INSERT INTO `categories` (`id`, `name`, `description`, `created_at`) VALUES
(1, 'Roads', 'Potholes, broken roads, damaged pavements, and road obstruction issues', '2026-01-01 09:00:00'),
(2, 'Streetlights', 'Non-functional streetlights, broken poles, and exposed wiring hazards', '2026-01-01 09:00:00'),
(3, 'Garbage', 'Overflowing community bins, uncollected waste, and illegal debris dumping', '2026-01-01 09:00:00'),
(4, 'Water Leakage', 'Main pipeline bursts, drinking water leakages, and broken public taps', '2026-01-01 09:00:00'),
(5, 'Drainage', 'Clogged storm drains, sewage overflow on road, and broken manhole covers', '2026-01-01 09:00:00'),
(6, 'Public Facilities', 'Damaged public park benches, broken bus shelters, and vandalized signs', '2026-01-01 09:00:00');

-- ---------------------------------------------------------------------
-- 3. Complaints (~20 items across all statuses)
-- ---------------------------------------------------------------------
INSERT INTO `complaints`
(`id`, `complaint_code`, `user_id`, `category_id`, `title`, `description`, `location_text`, `latitude`, `longitude`, `image_path`, `priority`, `status`, `assigned_staff_id`, `resolution_notes`, `duplicate_of`, `created_at`, `updated_at`)
VALUES
-- 1. Roads - Closed
(1, 'FN-2026-00001', 4, 1, 'Dangerous pothole near MG Road Metro Pillar 142', 'A massive pothole has opened up right after recent rains. Multiple two-wheelers have skidded and had near-miss accidents during peak traffic hours.', 'MG Road near Pillar 142, Ward 12, Bengaluru', 12.97159870, 77.59456270, NULL, 'high', 'Closed', 2, 'Pothole asphalt filling completed, compacted with roller, inspected and verified by municipal engineer.', NULL, '2026-01-18 10:15:00', '2026-01-22 17:30:00'),

-- 2. Streetlights - Resolved
(2, 'FN-2026-00002', 5, 2, 'Continuous flickering streetlights in 4th Cross Indiranagar', 'Three consecutive LED streetlights have been flickering constantly for the past 4 days, causing total darkness in the corner lane.', '4th Cross, 12th Main, Indiranagar, Bengaluru', 12.97836900, 77.64083500, NULL, 'medium', 'Resolved', 3, 'Replaced faulty capacitor and LED driver unit on all three lamp posts. Verified illumination test at 7:30 PM.', NULL, '2026-01-20 18:40:00', '2026-01-23 11:20:00'),

-- 3. Garbage - In Progress
(3, 'FN-2026-00003', 6, 3, 'Massive uncollected garbage mound outside Community Hall', 'Garbage collection truck has skipped this point for 3 consecutive days. Stray dogs and cows are scattering waste across the road.', 'Near Ward 45 Community Hall, Jayanagar 4th Block', 12.92986900, 77.58242500, NULL, 'high', 'In Progress', 2, 'Sanitation truck dispatched with team. Primary lifting underway, bleaching powder to be applied.', NULL, '2026-01-25 08:30:00', '2026-01-26 10:00:00'),

-- 4. Water Leakage - Assigned
(4, 'FN-2026-00004', 4, 4, 'Major drinking water pipe burst flooding residential lane', 'Clean drinking water is gushing out under high pressure from beneath the paved footpath, wasting thousands of liters.', 'Opposite House #42, Koramangala 5th Block', 12.93524200, 77.62446200, NULL, 'urgent', 'Assigned', 3, NULL, NULL, '2026-01-26 07:15:00', '2026-01-26 08:45:00'),

-- 5. Drainage - Verified
(5, 'FN-2026-00005', 5, 5, 'Open and damaged sewage manhole cover on walking path', 'Concrete lid has shattered into pieces leaving a 3-foot deep drop open to pedestrians and children.', 'Service Road, Outer Ring Road, Bellandur', 12.92603100, 77.67624600, NULL, 'urgent', 'Verified', NULL, NULL, NULL, '2026-01-26 09:20:00', '2026-01-26 10:15:00'),

-- 6. Public Facilities - Reported
(6, 'FN-2026-00006', 6, 6, 'Vandalized children swing set in Shanti Park', 'Two iron chains of the children swing are snapped and hanging loose with sharp edges exposed.', 'Shanti Park, BTM Layout 2nd Stage', 12.91657600, 77.61011600, NULL, 'medium', 'Reported', NULL, NULL, NULL, '2026-01-26 11:00:00', '2026-01-26 11:00:00'),

-- 7. Roads - Rejected
(7, 'FN-2026-00007', 4, 1, 'Demand for speed breaker inside gated apartment community', 'Need speed hump installed inside our private apartment society compound to control delivery bikes.', 'Green Meadows Apartments, Internal Driveway, Sarjapur Road', 12.91234000, 77.68541000, NULL, 'low', 'Rejected', NULL, 'Rejected: Municipal corporation is not authorized to execute road works inside private gated residential properties.', NULL, '2026-01-15 14:00:00', '2026-01-16 11:30:00'),

-- 8. Roads - In Progress
(8, 'FN-2026-00008', 5, 1, 'Cave-in of tar surface near drainage trench', 'Recent telecom fiber digging left an unpaved patch that has sunk 8 inches below road grade.', '17th Main Road, HSR Layout Sector 3', 12.91162200, 77.63886200, NULL, 'high', 'In Progress', 2, 'Gravel base re-leveled. Hot mix bitumen paving scheduled for tonight after peak traffic.', NULL, '2026-01-23 15:10:00', '2026-01-25 14:00:00'),

-- 9. Streetlights - Assigned
(9, 'FN-2026-00009', 6, 2, 'Pole light knocked over by heavy transport vehicle', 'A container truck struck streetlight pole #L-44. The pole is bent at a 45 degree angle and cables are dangling.', 'Hosur Road Service Lane, Electronic City Phase 1', 12.84521400, 77.66016800, NULL, 'urgent', 'Assigned', 3, NULL, NULL, '2026-01-25 21:40:00', '2026-01-26 09:00:00'),

-- 10. Garbage - Closed
(10, 'FN-2026-00010', 4, 3, 'Commercial fish market waste dumped at lake boundary', 'Plastic crates and rotting fish entrails dumped near the lake jogging track creating foul odor and hygiene hazard.', 'Agara Lake North Promenade, HSR Layout', 12.92341200, 77.64812000, NULL, 'high', 'Closed', 2, 'Waste fully cleared by bulk sanitation squad. Notice served to nearby market vendors with strict warning.', NULL, '2026-01-12 09:00:00', '2026-01-14 16:00:00'),

-- 11. Water Leakage - Resolved
(11, 'FN-2026-00011', 5, 4, 'Leaking overhead municipal distribution valve', 'Water valve dripping steadily at approximately 20 liters per hour since yesterday morning.', 'Near Water Tank, Malleshwaram 8th Cross', 13.00314000, 77.57022000, NULL, 'medium', 'Resolved', 3, 'Gasket replaced on 6-inch gate valve and pressure tested up to 4.5 bar with zero leaks.', NULL, '2026-01-21 11:30:00', '2026-01-24 15:45:00'),

-- 12. Drainage - In Progress
(12, 'FN-2026-00012', 6, 5, 'Overflowing septic drainage spilling into stormwater drain', 'Untreated blackwater backflow detected near primary school during morning hours.', 'Cross 7, Rajajinagar 2nd Block', 12.99842000, 77.55410000, NULL, 'urgent', 'In Progress', 2, 'Jetting machine deployed to clear silt blockage in downstream 600mm line.', NULL, '2026-01-24 10:00:00', '2026-01-25 16:30:00'),

-- 13. Public Facilities - Verified
(13, 'FN-2026-00013', 4, 6, 'Damaged bus shelter glass panel and roof sheets', 'Strong winds shattered one glass side panel and loose aluminum roof sheets are clattering dangerously.', 'Bustop opposite Forum Mall, Hosur Road, Koramangala', 12.93489000, 77.61123000, NULL, 'medium', 'Verified', NULL, NULL, NULL, '2026-01-25 17:00:00', '2026-01-26 09:30:00'),

-- 14. Roads - Reported
(14, 'FN-2026-00014', 5, 1, 'Deep road trench left unfilled after water pipeline repair', 'Water board completed pipe laying 10 days ago but did not restore the road cut, blocking half the lane.', '10th Main, Vijayanagar, Bengaluru', 12.96821000, 77.53542000, NULL, 'medium', 'Reported', NULL, NULL, NULL, '2026-01-26 12:15:00', '2026-01-26 12:15:00'),

-- 15. Streetlights - Closed
(15, 'FN-2026-00015', 6, 2, 'Dark stretch near Girls Hostel due to burned out bulbs', 'Five solar streetlight batteries died and the entire 200m stretch is Pitch dark at night, raising safety concerns.', 'Near Maharani College Hostel, Palace Road', 12.98124000, 77.58912000, NULL, 'high', 'Closed', 3, 'All 5 solar batteries replaced under warranty and dusk-to-dawn sensors recalibrated.', NULL, '2026-01-08 19:30:00', '2026-01-11 18:00:00'),

-- 16. Garbage - Reported (Possible duplicate of #3)
(16, 'FN-2026-00016', 4, 3, 'Piles of garbage dumped outside Jayanagar community hall', 'Waste and food containers left rotting near community hall gate.', 'Community Hall Gate, Jayanagar 4th Block', 12.92991000, 77.58238000, NULL, 'medium', 'Reported', NULL, NULL, 3, '2026-01-26 13:00:00', '2026-01-26 13:00:00'),

-- 17. Water Leakage - In Progress
(17, 'FN-2026-00017', 5, 4, 'Drinking water line contaminated by nearby sewer line', 'Tap water smells foul and appears cloudy in ward 31 residential houses.', 'Kaveri Layout, Mahadevapura', 12.98921000, 77.69842000, NULL, 'urgent', 'In Progress', 3, 'Water supply temporarily isolated for sanitary inspection. Source of cross-contamination identified.', NULL, '2026-01-24 14:15:00', '2026-01-26 11:00:00'),

-- 18. Drainage - Closed
(18, 'FN-2026-00018', 6, 5, 'Plastic bags clogging storm water drainage grate', 'Water logging up to 1 foot whenever moderate rain occurs due to choked drainage grates.', 'CMH Road Junction, Indiranagar', 12.97811000, 77.63980000, NULL, 'medium', 'Closed', 2, 'Grates lifted and 2 truckloads of plastic debris extracted. Water drainage flow restored completely.', NULL, '2026-01-05 16:00:00', '2026-01-08 12:00:00'),

-- 19. Public Facilities - Assigned
(19, 'FN-2026-00019', 4, 6, 'Non-functional public e-toilet near Bus Stand', 'Automated coin validator jammed and water flush pump not running.', 'Opposite Majestic Central Bus Stand, Subhash Nagar', 12.97743000, 77.57129000, NULL, 'low', 'Assigned', 2, NULL, NULL, '2026-01-25 15:30:00', '2026-01-26 09:45:00'),

-- 20. Roads - Verified
(20, 'FN-2026-00020', 5, 1, 'Loose gravel on sharp curve causing two-wheeler skids', 'Sub-contractor spilled half-inch stones across the turning without cleaning or warning signboards.', 'Ring Road underpass curve, Hebbal', 13.03582000, 77.59702000, NULL, 'high', 'Verified', NULL, NULL, NULL, '2026-01-26 08:00:00', '2026-01-26 10:30:00');

-- ---------------------------------------------------------------------
-- 4. Complaint Status History
-- ---------------------------------------------------------------------
INSERT INTO `complaint_status_history`
(`complaint_id`, `old_status`, `new_status`, `changed_by`, `remarks`, `changed_at`)
VALUES
-- Complaint #1 (Reported -> Verified -> Assigned -> In Progress -> Resolved -> Closed)
(1, NULL, 'Reported', 4, 'Complaint logged by citizen', '2026-01-18 10:15:00'),
(1, 'Reported', 'Verified', 1, 'Inspected and verified as priority road safety issue', '2026-01-18 14:00:00'),
(1, 'Verified', 'Assigned', 1, 'Assigned to Ward Road Maintenance Engineer Rajesh Sharma', '2026-01-19 09:30:00'),
(1, 'Assigned', 'In Progress', 2, 'Work crew dispatched with asphalt repair equipment', '2026-01-20 11:00:00'),
(1, 'In Progress', 'Resolved', 2, 'Pothole asphalt filling completed and compacted', '2026-01-21 16:45:00'),
(1, 'Resolved', 'Closed', 1, 'Citizen confirmed resolution quality. Case closed.', '2026-01-22 17:30:00'),

-- Complaint #2 (Reported -> Verified -> Assigned -> In Progress -> Resolved)
(2, NULL, 'Reported', 5, 'Complaint submitted with street pictures', '2026-01-20 18:40:00'),
(2, 'Reported', 'Verified', 1, 'Electrical division verified flickering hazard', '2026-01-21 10:00:00'),
(2, 'Verified', 'Assigned', 1, 'Assigned to Senior Electrical Staff Priya Patel', '2026-01-21 11:30:00'),
(2, 'Assigned', 'In Progress', 3, 'Component replacement initiated atIndiranagar site', '2026-01-22 14:15:00'),
(2, 'In Progress', 'Resolved', 3, 'LED drivers replaced; illumination confirmed', '2026-01-23 11:20:00'),

-- Complaint #3 (Reported -> Verified -> Assigned -> In Progress)
(3, NULL, 'Reported', 6, 'Complaint registered for community hall waste', '2026-01-25 08:30:00'),
(3, 'Reported', 'Verified', 1, 'Verified accumulation of bio-waste', '2026-01-25 11:00:00'),
(3, 'Verified', 'Assigned', 1, 'Assigned to Sanitation Lead Rajesh Sharma', '2026-01-25 13:00:00'),
(3, 'Assigned', 'In Progress', 2, 'Sanitation truck on site. Loading in progress', '2026-01-26 10:00:00'),

-- Complaint #4 (Reported -> Verified -> Assigned)
(4, NULL, 'Reported', 4, 'Reported pressurized potable water pipe burst', '2026-01-26 07:15:00'),
(4, 'Reported', 'Verified', 1, 'High-volume water loss verified', '2026-01-26 08:00:00'),
(4, 'Verified', 'Assigned', 1, 'Assigned to Water Supply Specialist Priya Patel', '2026-01-26 08:45:00'),

-- Complaint #5 (Reported -> Verified)
(5, NULL, 'Reported', 5, 'Open manhole danger reported by pedestrian', '2026-01-26 09:20:00'),
(5, 'Reported', 'Verified', 1, 'Site inspection confirmed missing cover lid', '2026-01-26 10:15:00'),

-- Complaint #7 (Reported -> Rejected)
(7, NULL, 'Reported', 4, 'Speed bump request in private gated community', '2026-01-15 14:00:00'),
(7, 'Reported', 'Rejected', 1, 'Out of municipal boundary jurisdiction', '2026-01-16 11:30:00');

-- ---------------------------------------------------------------------
-- 5. Notifications
-- ---------------------------------------------------------------------
INSERT INTO `notifications` (`user_id`, `complaint_id`, `message`, `event_key`, `is_read`, `created_at`) VALUES
(4, 1, 'Your complaint FN-2026-00001 (Pothole near MG Road) was verified by Admin.', 'complaint:1:Verified:4', 1, '2026-01-18 14:00:00'),
(4, 1, 'Your complaint FN-2026-00001 has been assigned to Rajesh Sharma.', 'complaint:1:Assigned:4', 1, '2026-01-19 09:30:00'),
(4, 1, 'Rajesh Sharma marked your complaint FN-2026-00001 as In Progress.', 'complaint:1:In Progress:4', 1, '2026-01-20 11:00:00'),
(4, 1, 'Your complaint FN-2026-00001 has been Resolved.', 'complaint:1:Resolved:4', 1, '2026-01-21 16:45:00'),
(4, 1, 'Your complaint FN-2026-00001 is now Closed.', 'complaint:1:Closed:4', 0, '2026-01-22 17:30:00'),
(5, 2, 'Your complaint FN-2026-00002 has been verified by the municipal authority.', 'complaint:2:Verified:5', 1, '2026-01-21 10:00:00'),
(5, 2, 'Priya Patel marked your complaint FN-2026-00002 as In Progress.', 'complaint:2:In Progress:5', 1, '2026-01-22 14:15:00'),
(5, 2, 'Your complaint FN-2026-00002 has been Resolved by Priya Patel.', 'complaint:2:Resolved:5', 0, '2026-01-23 11:20:00'),
(6, 3, 'Your complaint FN-2026-00003 is currently In Progress.', 'complaint:3:In Progress:6', 0, '2026-01-26 10:00:00'),
(4, 4, 'Your urgent complaint FN-2026-00004 has been assigned to Priya Patel.', 'complaint:4:Assigned:4', 0, '2026-01-26 08:45:00'),
(4, 7, 'Your complaint FN-2026-00007 was rejected: Out of municipal jurisdiction.', 'complaint:7:Rejected:4', 1, '2026-01-16 11:30:00');

