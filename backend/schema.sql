-- Excel Pivot Studio - MariaDB schema
-- Run in MariaDB/XAMPP (phpMyAdmin or mysql client)

CREATE DATABASE IF NOT EXISTS `excel_pivot_studio`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `excel_pivot_studio`;

CREATE TABLE IF NOT EXISTS `users` (
  `id` CHAR(36) NOT NULL,
  `email` VARCHAR(255) NULL,
  `name` VARCHAR(255) NULL,
  `password_hash` VARCHAR(255) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `upload_sessions` (
  `id` CHAR(36) NOT NULL,
  `user_id` CHAR(36) NULL,
  `session_token` VARCHAR(64) NOT NULL,
  `original_filename` VARCHAR(255) NOT NULL,
  `stored_filename` VARCHAR(255) NOT NULL,
  `file_path` VARCHAR(500) NOT NULL,
  `file_size` BIGINT NOT NULL,
  `file_type` VARCHAR(20) NOT NULL,
  `sheet_names` JSON NULL,
  `selected_sheet` VARCHAR(255) NULL,
  `column_metadata` JSON NULL,
  `row_count` INT NULL,
  `status` VARCHAR(30) NOT NULL DEFAULT 'uploaded',
  `expires_at` DATETIME NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_upload_sessions_token` (`session_token`),
  KEY `ix_upload_sessions_user_id` (`user_id`),
  KEY `ix_upload_sessions_expires_at` (`expires_at`),
  KEY `ix_upload_sessions_status_created` (`status`, `created_at`),
  CONSTRAINT `fk_upload_sessions_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `pivot_reports` (
  `id` CHAR(36) NOT NULL,
  `upload_session_id` CHAR(36) NOT NULL,
  `name` VARCHAR(255) NOT NULL,
  `description` TEXT NULL,
  `pivot_config` JSON NOT NULL,
  `options` JSON NULL,
  `last_result_meta` JSON NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `ix_pivot_reports_upload_session_id` (`upload_session_id`),
  CONSTRAINT `fk_pivot_reports_upload_session_id` FOREIGN KEY (`upload_session_id`) REFERENCES `upload_sessions` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `pivot_report_history` (
  `id` CHAR(36) NOT NULL,
  `report_id` CHAR(36) NOT NULL,
  `pivot_config` JSON NOT NULL,
  `options` JSON NULL,
  `note` VARCHAR(255) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `ix_pivot_report_history_report_id` (`report_id`),
  KEY `ix_pivot_report_history_created_at` (`created_at`),
  CONSTRAINT `fk_pivot_report_history_report_id` FOREIGN KEY (`report_id`) REFERENCES `pivot_reports` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
