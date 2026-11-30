-- Run this script in MySQL Workbench using a MySQL administrator account.
-- Replace the sample password with a password of your choice before executing.
CREATE DATABASE IF NOT EXISTS event_manager
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'event_manager_app'@'localhost'
  IDENTIFIED BY 'REPLACE_WITH_YOUR_PASSWORD';
GRANT ALL PRIVILEGES ON event_manager.* TO 'event_manager_app'@'localhost';
FLUSH PRIVILEGES;
