-- ReclaimAI MySQL schema (plain SQL, no ORM). Run with:  python init_db.py

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(30) NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user','finder','staff','admin') NOT NULL DEFAULT 'user',
    failed_verifications INT NOT NULL DEFAULT 0,
    status ENUM('active','suspended') NOT NULL DEFAULT 'active',
    trust_score INT NOT NULL DEFAULT 50,
    email_verified TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS recovery_points (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    address VARCHAR(255) NOT NULL,
    type VARCHAR(40) NOT NULL DEFAULT 'Community',
    phone VARCHAR(30) NULL,
    lat DECIMAL(9,6) NULL,
    lng DECIMAL(9,6) NULL,
    verified TINYINT(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS lost_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category VARCHAR(50) NOT NULL,
    lost_at DATETIME NOT NULL,
    location VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    unique_marks TEXT NULL,
    contact_pref VARCHAR(40) NOT NULL DEFAULT 'In-app messaging only',
    status ENUM('draft','open','claimed','recovered') NOT NULL DEFAULT 'open',
    flagged TINYINT(1) NOT NULL DEFAULT 0,
    removed TINYINT(1) NOT NULL DEFAULT 0,
    lat DECIMAL(9,6) NULL,
    lng DECIMAL(9,6) NULL,
    colour VARCHAR(40) NULL,
    brand VARCHAR(60) NULL,
    category_confidence INT NULL,
    needs_review TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS found_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category VARCHAR(50) NOT NULL,
    found_at DATETIME NOT NULL,
    location VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    custody ENUM('held','dropped') NOT NULL DEFAULT 'held',
    vault_item_id INT NULL,
    recovery_point_id INT NULL,
    status ENUM('open','claimed','recovered') NOT NULL DEFAULT 'open',
    flagged TINYINT(1) NOT NULL DEFAULT 0,
    removed TINYINT(1) NOT NULL DEFAULT 0,
    lat DECIMAL(9,6) NULL,
    lng DECIMAL(9,6) NULL,
    colour VARCHAR(40) NULL,
    brand VARCHAR(60) NULL,
    category_confidence INT NULL,
    needs_review TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recovery_point_id) REFERENCES recovery_points(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS report_images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    report_type ENUM('lost','found') NOT NULL,
    report_id INT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_report (report_type, report_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ownership_claims (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    found_report_id INT NOT NULL,
    lost_report_id INT NOT NULL,
    match_score INT NOT NULL DEFAULT 0,
    verification_confidence INT NULL,
    status ENUM('pending','verified','review','rejected') NOT NULL DEFAULT 'pending',
    stage ENUM('Submitted','Under Review','Verification','Approved','Rejected') NOT NULL DEFAULT 'Submitted',
    rejection_reason VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_found (user_id, found_report_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (found_report_id) REFERENCES found_reports(id) ON DELETE CASCADE,
    FOREIGN KEY (lost_report_id) REFERENCES lost_reports(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Private answers: never shown to the finder
CREATE TABLE IF NOT EXISTS claim_answers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    claim_id INT NOT NULL,
    question VARCHAR(255) NOT NULL,
    answer VARCHAR(255) NOT NULL,
    FOREIGN KEY (claim_id) REFERENCES ownership_claims(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS recovery_cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    claim_id INT NOT NULL UNIQUE,
    recovery_point_id INT NULL,
    stage TINYINT NOT NULL DEFAULT 2,
    slot_at DATETIME NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (claim_id) REFERENCES ownership_claims(id) ON DELETE CASCADE,
    FOREIGN KEY (recovery_point_id) REFERENCES recovery_points(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS chat_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    case_id INT NOT NULL,
    sender_id INT NULL,
    kind ENUM('user','system') NOT NULL DEFAULT 'user',
    body VARCHAR(300) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_case (case_id),
    FOREIGN KEY (case_id) REFERENCES recovery_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= Sprint 3 =================

-- Admin / staff action history (moderation, roles, duplicates, recovery points)
CREATE TABLE IF NOT EXISTS audit_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT NULL,
    action VARCHAR(100) NOT NULL,
    target VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 1.3: decision on a flagged duplicate pair, e.g. pair_key 'LR-1~LR-3'
CREATE TABLE IF NOT EXISTS duplicate_decisions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pair_key VARCHAR(50) NOT NULL UNIQUE,
    report_a VARCHAR(20) NOT NULL,
    report_b VARCHAR(20) NOT NULL,
    status ENUM('merged','separated') NOT NULL,
    decided_by INT NULL,
    decided_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (decided_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 2.4: handover bookings at verified recovery points
CREATE TABLE IF NOT EXISTS handovers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    claim_id INT NOT NULL,
    recovery_point_id INT NOT NULL,
    scheduled_for DATETIME NOT NULL,
    status ENUM('Scheduled','Completed') NOT NULL DEFAULT 'Scheduled',
    booked_by INT NULL,
    confirmed_by INT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (claim_id) REFERENCES ownership_claims(id) ON DELETE CASCADE,
    FOREIGN KEY (recovery_point_id) REFERENCES recovery_points(id) ON DELETE CASCADE,
    FOREIGN KEY (booked_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (confirmed_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 4.4: alert sensitivity per user
CREATE TABLE IF NOT EXISTS alert_settings (
    user_id INT PRIMARY KEY,
    threshold INT NOT NULL DEFAULT 60,
    email_alerts TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 4.4: potential match alerts (one per lost/found pair, shown to the lost report's owner)
CREATE TABLE IF NOT EXISTS match_alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    lost_report_id INT NOT NULL,
    found_report_id INT NOT NULL,
    score INT NOT NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_pair (lost_report_id, found_report_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (lost_report_id) REFERENCES lost_reports(id) ON DELETE CASCADE,
    FOREIGN KEY (found_report_id) REFERENCES found_reports(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 5.3: private details of a lost item (never public) used for verification questions
CREATE TABLE IF NOT EXISTS lost_report_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    lost_report_id INT NOT NULL,
    attr_key VARCHAR(40) NOT NULL,
    attr_value VARCHAR(255) NOT NULL,
    UNIQUE KEY uq_attr (lost_report_id, attr_key),
    FOREIGN KEY (lost_report_id) REFERENCES lost_reports(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 5.3: result of the latest verification (the answers themselves are never stored)
CREATE TABLE IF NOT EXISTS verification_results (
    claim_id INT PRIMARY KEY,
    status ENUM('Under Review','Verified','Verification Failed') NOT NULL DEFAULT 'Under Review',
    confidence INT NULL,
    attempts INT NOT NULL DEFAULT 0,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (claim_id) REFERENCES ownership_claims(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 3.2: attributes a user confirmed after extraction
CREATE TABLE IF NOT EXISTS saved_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category VARCHAR(50) NULL,
    colour VARCHAR(100) NULL,
    brand VARCHAR(100) NULL,
    model VARCHAR(100) NULL,
    marks VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= Sprint 4 =================

-- Stories 3.4 / 3.5: named places with coordinates, used to measure the distance between two locations
CREATE TABLE IF NOT EXISTS areas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    keywords VARCHAR(255) NOT NULL,
    lat DECIMAL(9,6) NOT NULL,
    lng DECIMAL(9,6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 4.5: factor weights, radius and time window (editable by an administrator)
CREATE TABLE IF NOT EXISTS match_settings (
    name VARCHAR(40) PRIMARY KEY,
    value VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 4.5: the final match record with every contributing factor score stored beside it
CREATE TABLE IF NOT EXISTS match_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    lost_report_id INT NOT NULL,
    found_report_id INT NOT NULL,
    total INT NOT NULL,
    category_score INT NOT NULL,
    description_score INT NOT NULL,
    location_score INT NOT NULL,
    time_score INT NOT NULL,
    image_score INT NULL,
    semantic_score INT NULL,
    distance_km DECIMAL(8,2) NULL,
    gap_hours DECIMAL(8,1) NOT NULL DEFAULT 0,
    computed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_match (lost_report_id, found_report_id),
    FOREIGN KEY (lost_report_id) REFERENCES lost_reports(id) ON DELETE CASCADE,
    FOREIGN KEY (found_report_id) REFERENCES found_reports(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 5.4: every stage change of a claim, with who did it and when
CREATE TABLE IF NOT EXISTS claim_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    claim_id INT NOT NULL,
    stage ENUM('Submitted','Under Review','Verification','Approved','Rejected') NOT NULL,
    actor_id INT NULL,
    note VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_claim (claim_id),
    FOREIGN KEY (claim_id) REFERENCES ownership_claims(id) ON DELETE CASCADE,
    FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 1.5: what raised or lowered a user's trust score (never based on peer ratings)
CREATE TABLE IF NOT EXISTS trust_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    event VARCHAR(40) NOT NULL,
    points INT NOT NULL,
    ref VARCHAR(40) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_trust (user_id, event, ref),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 2.5: registered belongings vault (private to the owner)
CREATE TABLE IF NOT EXISTS vault_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    description TEXT NULL,
    identifying_details VARCHAR(255) NULL,
    usual_location VARCHAR(255) NULL,
    photo VARCHAR(255) NULL,
    qr_token VARCHAR(40) NULL UNIQUE,
    qr_active TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= Sprint 5 + final completion =================

-- Email / OTP verification and password reset (codes are stored hashed, never in plain text)
CREATE TABLE IF NOT EXISTS otp_codes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    purpose ENUM('verify','reset') NOT NULL,
    code_hash CHAR(64) NOT NULL,
    expires_at DATETIME NOT NULL,
    attempts INT NOT NULL DEFAULT 0,
    used TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_otp (user_id, purpose),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Development mailbox: every email the site sends is also kept here
CREATE TABLE IF NOT EXISTS email_outbox (
    id INT AUTO_INCREMENT PRIMARY KEY,
    to_email VARCHAR(150) NOT NULL,
    subject VARCHAR(200) NOT NULL,
    body TEXT NOT NULL,
    sent TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Free API cache: OpenStreetMap Nominatim answers (so every place is looked up only once)
CREATE TABLE IF NOT EXISTS geocode_cache (
    query VARCHAR(255) PRIMARY KEY,
    lat DECIMAL(9,6) NULL,
    lng DECIMAL(9,6) NULL,
    found TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Free API cache: Datamuse "means like" words used for meaning-based description matching
CREATE TABLE IF NOT EXISTS synonym_cache (
    word VARCHAR(60) PRIMARY KEY,
    synonyms VARCHAR(500) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 24: automatic notifications when a status changes (claim stage, handover, QR scan...)
CREATE TABLE IF NOT EXISTS status_updates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    body VARCHAR(300) NOT NULL,
    link VARCHAR(200) NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user (user_id, is_read),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Story 23: a participant reports a chat thread for abuse; staff review it
CREATE TABLE IF NOT EXISTS chat_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    case_id INT NOT NULL,
    reporter_id INT NULL,
    reason VARCHAR(255) NOT NULL,
    status ENUM('open','reviewed') NOT NULL DEFAULT 'open',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES recovery_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- "Not a match": a user hides a suggested match
CREATE TABLE IF NOT EXISTS match_dismissals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    lost_report_id INT NOT NULL,
    found_report_id INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_dismiss (user_id, lost_report_id, found_report_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
