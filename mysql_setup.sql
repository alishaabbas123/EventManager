-- Run in MySQL Workbench as an administrator. Replace the sample password first.
CREATE DATABASE IF NOT EXISTS event_manager
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'event_manager_app'@'localhost'
  IDENTIFIED BY 'MySQL@root26';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, DROP
  ON event_manager.* TO 'event_manager_app'@'localhost';
FLUSH PRIVILEGES;
