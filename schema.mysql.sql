-- MySQL schema for `jira_tickets` table
CREATE TABLE IF NOT EXISTS jira_tickets (
  ticket_number         VARCHAR(32)  NOT NULL PRIMARY KEY,
  reporter              VARCHAR(255),
  total_drive_count     INT,
  label_change_required TINYINT(1),
  fw_required          TINYINT(1),
  ls_required          TINYINT(1),
  vpd_required         TINYINT(1),
  ticket_weight         DECIMAL(10,2),
  drives_updated        INT,
  drives_relabeled      INT,
  description           LONGTEXT,
  status                VARCHAR(128),
  type                  VARCHAR(128),
  priority              VARCHAR(128),
  assignee              VARCHAR(255),
  parent_link           VARCHAR(64),
  updated_at            DATETIME,
  created_at            DATETIME,
  raw_json              LONGTEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ticket_work_log (
  id               BIGINT AUTO_INCREMENT PRIMARY KEY,
  ticket_number    VARCHAR(32) NOT NULL,
  work_date        DATE        NOT NULL,
  drives_updated   INT         NOT NULL DEFAULT 0,
  drives_relabeled INT         NOT NULL DEFAULT 0,
  note             TEXT,
  worker           VARCHAR(255),
  created_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_twl_ticket FOREIGN KEY (ticket_number)
      REFERENCES jira_tickets(ticket_number)
      ON DELETE CASCADE,
  CONSTRAINT uq_twl UNIQUE (ticket_number, work_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
