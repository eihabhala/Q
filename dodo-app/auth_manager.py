#!/usr/bin/env python3
"""
Comprehensive Authentication and Authorization Manager for DoDo AI Terminal Control
Multi-factor authentication, role-based access control, and advanced security features
"""

import os
import json
import time
import hmac
import hashlib
import secrets
import sqlite3
import logging
import qrcode
import pyotp
import bcrypt
from typing import Dict, List, Optional, Tuple, Set
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import jwt
from enum import Enum

class UserRole(Enum):
    ADMIN = "admin"
    POWER_USER = "power_user"
    STANDARD_USER = "standard_user"
    GUEST = "guest"
    RESTRICTED = "restricted"

class Permission(Enum):
    # Command execution permissions
    EXECUTE_SAFE_COMMANDS = "execute_safe_commands"
    EXECUTE_PRIVILEGED_COMMANDS = "execute_privileged_commands"
    EXECUTE_SYSTEM_COMMANDS = "execute_system_commands"
    EXECUTE_NETWORK_COMMANDS = "execute_network_commands"
    
    # AI model permissions
    USE_OPENAI_MODELS = "use_openai_models"
    USE_ANTHROPIC_MODELS = "use_anthropic_models"
    USE_GOOGLE_MODELS = "use_google_models"
    USE_LOCAL_MODELS = "use_local_models"
    USE_PREMIUM_MODELS = "use_premium_models"
    
    # System permissions
    VIEW_LOGS = "view_logs"
    MODIFY_CONFIG = "modify_config"
    MANAGE_USERS = "manage_users"
    VIEW_SECURITY_REPORTS = "view_security_reports"
    EMERGENCY_SHUTDOWN = "emergency_shutdown"
    
    # Data permissions
    ACCESS_SENSITIVE_DATA = "access_sensitive_data"
    EXPORT_DATA = "export_data"
    DELETE_DATA = "delete_data"

class AuthenticationManager:
    """Comprehensive authentication and authorization system"""
    
    def __init__(self, config_manager, security_manager):
        self.config = config_manager
        self.security = security_manager
        self.db_path = os.path.join(os.path.dirname(__file__), 'auth.db')
        self.jwt_secret = self._get_or_create_jwt_secret()
        self.session_timeout = self.config.get('auth', {}).get('session_timeout', 3600)
        self.max_login_attempts = self.config.get('auth', {}).get('max_login_attempts', 5)
        self.lockout_duration = self.config.get('auth', {}).get('lockout_duration', 900)  # 15 minutes
        
        # Role-based permissions
        self.role_permissions = self._define_role_permissions()
        
        # Active sessions and tokens
        self.active_sessions = {}
        self.refresh_tokens = {}
        self.login_attempts = {}
        self.locked_accounts = {}
        
        # Initialize database
        self._init_auth_database()
        
        # Create default admin user if none exists
        self._create_default_admin()
        
        logging.info("Authentication Manager initialized")
    
    def _get_or_create_jwt_secret(self) -> str:
        """Get or create JWT signing secret"""
        secret_file = os.path.join(os.path.dirname(__file__), '.jwt_secret')
        
        if os.path.exists(secret_file):
            with open(secret_file, 'r') as f:
                return f.read().strip()
        else:
            secret = secrets.token_urlsafe(64)
            with open(secret_file, 'w') as f:
                f.write(secret)
            os.chmod(secret_file, 0o600)
            return secret
    
    def _define_role_permissions(self) -> Dict[UserRole, Set[Permission]]:
        """Define permissions for each role"""
        return {
            UserRole.ADMIN: {
                Permission.EXECUTE_SAFE_COMMANDS,
                Permission.EXECUTE_PRIVILEGED_COMMANDS,
                Permission.EXECUTE_SYSTEM_COMMANDS,
                Permission.EXECUTE_NETWORK_COMMANDS,
                Permission.USE_OPENAI_MODELS,
                Permission.USE_ANTHROPIC_MODELS,
                Permission.USE_GOOGLE_MODELS,
                Permission.USE_LOCAL_MODELS,
                Permission.USE_PREMIUM_MODELS,
                Permission.VIEW_LOGS,
                Permission.MODIFY_CONFIG,
                Permission.MANAGE_USERS,
                Permission.VIEW_SECURITY_REPORTS,
                Permission.EMERGENCY_SHUTDOWN,
                Permission.ACCESS_SENSITIVE_DATA,
                Permission.EXPORT_DATA,
                Permission.DELETE_DATA
            },
            UserRole.POWER_USER: {
                Permission.EXECUTE_SAFE_COMMANDS,
                Permission.EXECUTE_PRIVILEGED_COMMANDS,
                Permission.EXECUTE_NETWORK_COMMANDS,
                Permission.USE_OPENAI_MODELS,
                Permission.USE_ANTHROPIC_MODELS,
                Permission.USE_GOOGLE_MODELS,
                Permission.USE_LOCAL_MODELS,
                Permission.USE_PREMIUM_MODELS,
                Permission.VIEW_LOGS,
                Permission.VIEW_SECURITY_REPORTS,
                Permission.EXPORT_DATA
            },
            UserRole.STANDARD_USER: {
                Permission.EXECUTE_SAFE_COMMANDS,
                Permission.USE_OPENAI_MODELS,
                Permission.USE_LOCAL_MODELS,
                Permission.VIEW_LOGS
            },
            UserRole.GUEST: {
                Permission.EXECUTE_SAFE_COMMANDS,
                Permission.USE_LOCAL_MODELS
            },
            UserRole.RESTRICTED: {
                Permission.USE_LOCAL_MODELS
            }
        }
    
    def _init_auth_database(self):
        """Initialize authentication database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'standard_user',
                    is_active BOOLEAN DEFAULT 1,
                    is_2fa_enabled BOOLEAN DEFAULT 0,
                    totp_secret TEXT,
                    backup_codes TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_login DATETIME,
                    failed_login_attempts INTEGER DEFAULT 0,
                    locked_until DATETIME,
                    password_changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    must_change_password BOOLEAN DEFAULT 0
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    session_token TEXT UNIQUE,
                    refresh_token TEXT UNIQUE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME,
                    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
                    ip_address TEXT,
                    user_agent TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS login_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    ip_address TEXT,
                    success BOOLEAN,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    user_agent TEXT,
                    failure_reason TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    permission TEXT,
                    granted_by INTEGER,
                    granted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME,
                    FOREIGN KEY (user_id) REFERENCES users (id),
                    FOREIGN KEY (granted_by) REFERENCES users (id)
                )
            ''')
    
    def _create_default_admin(self):
        """Create default admin user if none exists"""
        with sqlite3.connect(self.db_path) as conn:
            admin_exists = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'admin'"
            ).fetchone()[0]
            
            if admin_exists == 0:
                default_password = secrets.token_urlsafe(16)
                self.create_user(
                    username="admin",
                    password=default_password,
                    email="admin@localhost",
                    role=UserRole.ADMIN
                )
                
                # Save default credentials to file
                creds_file = os.path.join(os.path.dirname(__file__), 'default_admin.txt')
                with open(creds_file, 'w') as f:
                    f.write(f"Default Admin Credentials:\n")
                    f.write(f"Username: admin\n")
                    f.write(f"Password: {default_password}\n")
                    f.write(f"Please change this password immediately!\n")
                os.chmod(creds_file, 0o600)
                
                logging.warning(f"Default admin user created. Credentials saved to {creds_file}")
    
    def create_user(self, username: str, password: str, email: str = None, 
                   role: UserRole = UserRole.STANDARD_USER) -> Tuple[bool, str]:
        """Create new user account"""
        try:
            # Validate input
            if not username or len(username) < 3:
                return False, "Username must be at least 3 characters"
            
            if not password or len(password) < 8:
                return False, "Password must be at least 8 characters"
            
            # Check password strength
            if not self._is_strong_password(password):
                return False, "Password does not meet strength requirements"
            
            # Generate salt and hash password
            salt = bcrypt.gensalt()
            password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)
            
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO users (username, email, password_hash, salt, role)
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, email, password_hash.decode('utf-8'), 
                     salt.decode('utf-8'), role.value))
            
            logging.info(f"User created: {username} with role {role.value}")
            return True, "User created successfully"
            
        except sqlite3.IntegrityError:
            return False, "Username or email already exists"
        except Exception as e:
            logging.error(f"Failed to create user: {e}")
            return False, "Failed to create user"
    
    def authenticate(self, username: str, password: str, totp_code: str = None,
                    ip_address: str = None, user_agent: str = None) -> Tuple[bool, Dict]:
        """Authenticate user with optional 2FA"""
        try:
            # Check if account is locked
            if self._is_account_locked(username):
                self._log_login_attempt(username, ip_address, False, user_agent, "Account locked")
                return False, {"error": "Account is locked due to too many failed attempts"}
            
            # Get user from database
            with sqlite3.connect(self.db_path) as conn:
                user_data = conn.execute('''
                    SELECT id, username, password_hash, salt, role, is_active, 
                           is_2fa_enabled, totp_secret, failed_login_attempts
                    FROM users WHERE username = ?
                ''', (username,)).fetchone()
            
            if not user_data:
                self._increment_failed_attempts(username)
                self._log_login_attempt(username, ip_address, False, user_agent, "User not found")
                return False, {"error": "Invalid credentials"}
            
            user_id, username, stored_hash, salt, role, is_active, is_2fa_enabled, totp_secret, failed_attempts = user_data
            
            if not is_active:
                self._log_login_attempt(username, ip_address, False, user_agent, "Account disabled")
                return False, {"error": "Account is disabled"}
            
            # Verify password
            if not bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                self._increment_failed_attempts(username)
                self._log_login_attempt(username, ip_address, False, user_agent, "Invalid password")
                return False, {"error": "Invalid credentials"}
            
            # Check 2FA if enabled
            if is_2fa_enabled:
                if not totp_code:
                    return False, {"error": "2FA code required", "requires_2fa": True}
                
                if not self._verify_totp(totp_secret, totp_code):
                    self._increment_failed_attempts(username)
                    self._log_login_attempt(username, ip_address, False, user_agent, "Invalid 2FA code")
                    return False, {"error": "Invalid 2FA code"}
            
            # Reset failed attempts on successful login
            self._reset_failed_attempts(username)
            
            # Create session
            session_data = self._create_session(user_id, username, role, ip_address, user_agent)
            
            # Update last login
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    UPDATE users SET last_login = CURRENT_TIMESTAMP 
                    WHERE id = ?
                ''', (user_id,))
            
            self._log_login_attempt(username, ip_address, True, user_agent, "Success")
            
            return True, {
                "user_id": user_id,
                "username": username,
                "role": role,
                "session_token": session_data["session_token"],
                "refresh_token": session_data["refresh_token"],
                "expires_at": session_data["expires_at"]
            }
            
        except Exception as e:
            logging.error(f"Authentication error: {e}")
            return False, {"error": "Authentication failed"}
    
    def _is_strong_password(self, password: str) -> bool:
        """Check if password meets strength requirements"""
        if len(password) < 8:
            return False
        
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    def _is_account_locked(self, username: str) -> bool:
        """Check if account is locked due to failed attempts"""
        with sqlite3.connect(self.db_path) as conn:
            result = conn.execute('''
                SELECT locked_until FROM users 
                WHERE username = ? AND locked_until > CURRENT_TIMESTAMP
            ''', (username,)).fetchone()
        
        return result is not None
    
    def _increment_failed_attempts(self, username: str):
        """Increment failed login attempts and lock account if necessary"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                UPDATE users 
                SET failed_login_attempts = failed_login_attempts + 1
                WHERE username = ?
            ''', (username,))
            
            # Check if account should be locked
            attempts = conn.execute('''
                SELECT failed_login_attempts FROM users WHERE username = ?
            ''', (username,)).fetchone()
            
            if attempts and attempts[0] >= self.max_login_attempts:
                lock_until = datetime.now() + timedelta(seconds=self.lockout_duration)
                conn.execute('''
                    UPDATE users 
                    SET locked_until = ?
                    WHERE username = ?
                ''', (lock_until, username))
                
                logging.warning(f"Account locked: {username} until {lock_until}")
    
    def _reset_failed_attempts(self, username: str):
        """Reset failed login attempts"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                UPDATE users 
                SET failed_login_attempts = 0, locked_until = NULL
                WHERE username = ?
            ''', (username,))
    
    def _create_session(self, user_id: int, username: str, role: str, 
                       ip_address: str, user_agent: str) -> Dict:
        """Create authenticated session"""
        session_token = secrets.token_urlsafe(32)
        refresh_token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(seconds=self.session_timeout)
        
        # Store session in database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO user_sessions 
                (user_id, session_token, refresh_token, expires_at, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, session_token, refresh_token, expires_at, ip_address, user_agent))
        
        # Store in memory for quick access
        self.active_sessions[session_token] = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "expires_at": expires_at,
            "ip_address": ip_address
        }
        
        self.refresh_tokens[refresh_token] = session_token
        
        return {
            "session_token": session_token,
            "refresh_token": refresh_token,
            "expires_at": expires_at.isoformat()
        }
    
    def validate_session(self, session_token: str) -> Tuple[bool, Dict]:
        """Validate session token"""
        try:
            # Check in-memory cache first
            if session_token in self.active_sessions:
                session_data = self.active_sessions[session_token]
                if datetime.now() < session_data["expires_at"]:
                    return True, session_data
                else:
                    # Session expired, remove from cache
                    del self.active_sessions[session_token]
            
            # Check database
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT s.user_id, u.username, u.role, s.expires_at, s.ip_address
                    FROM user_sessions s
                    JOIN users u ON s.user_id = u.id
                    WHERE s.session_token = ? AND s.is_active = 1 AND s.expires_at > CURRENT_TIMESTAMP
                ''', (session_token,)).fetchone()
            
            if result:
                user_id, username, role, expires_at, ip_address = result
                expires_at = datetime.fromisoformat(expires_at)
                
                session_data = {
                    "user_id": user_id,
                    "username": username,
                    "role": role,
                    "expires_at": expires_at,
                    "ip_address": ip_address
                }
                
                # Update cache
                self.active_sessions[session_token] = session_data
                
                # Update last activity
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute('''
                        UPDATE user_sessions 
                        SET last_activity = CURRENT_TIMESTAMP
                        WHERE session_token = ?
                    ''', (session_token,))
                
                return True, session_data
            
            return False, {"error": "Invalid or expired session"}
            
        except Exception as e:
            logging.error(f"Session validation error: {e}")
            return False, {"error": "Session validation failed"}
    
    def check_permission(self, session_token: str, permission: Permission) -> bool:
        """Check if user has specific permission"""
        is_valid, session_data = self.validate_session(session_token)
        if not is_valid:
            return False
        
        try:
            user_role = UserRole(session_data["role"])
            role_permissions = self.role_permissions.get(user_role, set())
            
            # Check role-based permissions
            if permission in role_permissions:
                return True
            
            # Check individual user permissions
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT COUNT(*) FROM user_permissions 
                    WHERE user_id = ? AND permission = ? 
                    AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                ''', (session_data["user_id"], permission.value)).fetchone()
            
            return result[0] > 0
            
        except Exception as e:
            logging.error(f"Permission check error: {e}")
            return False
    
    def enable_2fa(self, session_token: str) -> Tuple[bool, Dict]:
        """Enable 2FA for user"""
        is_valid, session_data = self.validate_session(session_token)
        if not is_valid:
            return False, {"error": "Invalid session"}
        
        try:
            # Generate TOTP secret
            secret = pyotp.random_base32()
            
            # Generate QR code
            totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
                name=session_data["username"],
                issuer_name="DoDo AI Terminal Control"
            )
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(totp_uri)
            qr.make(fit=True)
            
            # Generate backup codes
            backup_codes = [secrets.token_hex(4) for _ in range(10)]
            
            # Store in database (not yet enabled)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    UPDATE users 
                    SET totp_secret = ?, backup_codes = ?
                    WHERE id = ?
                ''', (secret, json.dumps(backup_codes), session_data["user_id"]))
            
            return True, {
                "secret": secret,
                "qr_code_uri": totp_uri,
                "backup_codes": backup_codes
            }
            
        except Exception as e:
            logging.error(f"2FA setup error: {e}")
            return False, {"error": "Failed to setup 2FA"}
    
    def confirm_2fa(self, session_token: str, totp_code: str) -> Tuple[bool, str]:
        """Confirm and activate 2FA"""
        is_valid, session_data = self.validate_session(session_token)
        if not is_valid:
            return False, "Invalid session"
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT totp_secret FROM users WHERE id = ?
                ''', (session_data["user_id"],)).fetchone()
            
            if not result or not result[0]:
                return False, "2FA not initialized"
            
            secret = result[0]
            
            if self._verify_totp(secret, totp_code):
                # Activate 2FA
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute('''
                        UPDATE users SET is_2fa_enabled = 1 WHERE id = ?
                    ''', (session_data["user_id"],))
                
                logging.info(f"2FA enabled for user: {session_data['username']}")
                return True, "2FA enabled successfully"
            else:
                return False, "Invalid TOTP code"
                
        except Exception as e:
            logging.error(f"2FA confirmation error: {e}")
            return False, "Failed to confirm 2FA"
    
    def _verify_totp(self, secret: str, code: str) -> bool:
        """Verify TOTP code"""
        try:
            totp = pyotp.TOTP(secret)
            return totp.verify(code, valid_window=1)  # Allow 30 second window
        except Exception:
            return False
    
    def _log_login_attempt(self, username: str, ip_address: str, success: bool, 
                          user_agent: str, failure_reason: str = None):
        """Log login attempt"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO login_attempts 
                    (username, ip_address, success, user_agent, failure_reason)
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, ip_address, success, user_agent, failure_reason))
        except Exception as e:
            logging.error(f"Failed to log login attempt: {e}")
    
    def logout(self, session_token: str) -> bool:
        """Logout user and invalidate session"""
        try:
            # Remove from memory
            if session_token in self.active_sessions:
                del self.active_sessions[session_token]
            
            # Remove from database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    UPDATE user_sessions 
                    SET is_active = 0 
                    WHERE session_token = ?
                ''', (session_token,))
            
            return True
            
        except Exception as e:
            logging.error(f"Logout error: {e}")
            return False
    
    def get_user_info(self, session_token: str) -> Tuple[bool, Dict]:
        """Get user information"""
        is_valid, session_data = self.validate_session(session_token)
        if not is_valid:
            return False, {"error": "Invalid session"}
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT username, email, role, is_2fa_enabled, created_at, last_login
                    FROM users WHERE id = ?
                ''', (session_data["user_id"],)).fetchone()
            
            if result:
                username, email, role, is_2fa_enabled, created_at, last_login = result
                return True, {
                    "username": username,
                    "email": email,
                    "role": role,
                    "is_2fa_enabled": bool(is_2fa_enabled),
                    "created_at": created_at,
                    "last_login": last_login,
                    "permissions": [p.value for p in self.role_permissions.get(UserRole(role), set())]
                }
            
            return False, {"error": "User not found"}
            
        except Exception as e:
            logging.error(f"Get user info error: {e}")
            return False, {"error": "Failed to get user info"}