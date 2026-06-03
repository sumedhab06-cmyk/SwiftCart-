-- Run this as SYSTEM to unlock and reset swiftcart user
-- Usage: sqlplus system/YourPassword@localhost:1521/XEPDB1 @fix_user.sql

-- Check current status
SELECT username, account_status, lock_date, expiry_date
FROM dba_users
WHERE username = 'SWIFTCART';

-- Unlock the account and reset password (in case it got locked)
ALTER USER swiftcart ACCOUNT UNLOCK;
ALTER USER swiftcart IDENTIFIED BY swiftcart123;

-- Verify it's open now
SELECT username, account_status FROM dba_users WHERE username = 'SWIFTCART';

COMMIT;
PROMPT Done. Try connecting now.
