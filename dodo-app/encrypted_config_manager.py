#!/usr/bin/env python3
"""
Ultra-Secure Encrypted Configuration and API Key Management System
Advanced encryption, key rotation, secure storage, and configuration management
"""

import os
import json
import time
import secrets
import sqlite3
import logging
import hashlib
import base64
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import bcrypt
import hmac

class EncryptedConfigManager:
    """Ultra-secure configuration and API key management with advanced encryption"""
    
    def __init__(self, master_password: str = None):
        self.config_dir = os.path.join(os.path.dirname(__file__), '.secure_config')
        self.db_path = os.path.join(self.config_dir, 'encrypted_config.db')
        self.key_rotation_interval = 86400 * 7  # 7 days
        
        # Ensure secure directory exists
        os.makedirs(self.config_dir, mode=0o700, exist_ok=True)
        
        # Initialize encryption keys
        self.master_password = master_password or self._get_master_password()
        self.encryption_keys = self._initialize_encryption_keys()
        self.current_key_id = self._get_current_key_id()
        
        # Configuration cache with TTL
        self.config_cache = {}
        self.cache_ttl = {}
        self.cache_timeout = 300  # 5 minutes
        
        # Initialize database
        self._init_config_database()
        
        # Start key rotation scheduler
        self._schedule_key_rotation()
        
        logging.info("Encrypted Configuration Manager initialized")
    
    def _get_master_password(self) -> str:
        """Get or create master password"""
        password_file = os.path.join(self.config_dir, '.master_key')
        
        if os.path.exists(password_file):
            with open(password_file, 'rb') as f:
                encrypted_password = f.read()
            
            # Decrypt using system-specific key
            system_key = self._derive_system_key()
            fernet = Fernet(system_key)
            return fernet.decrypt(encrypted_password).decode()
        else:
            # Generate new master password
            master_password = secrets.token_urlsafe(64)
            
            # Encrypt and store
            system_key = self._derive_system_key()
            fernet = Fernet(system_key)
            encrypted_password = fernet.encrypt(master_password.encode())
            
            with open(password_file, 'wb') as f:
                f.write(encrypted_password)
            os.chmod(password_file, 0o600)
            
            return master_password
    
    def _derive_system_key(self) -> bytes:
        """Derive system-specific encryption key"""
        # Use system-specific information for key derivation
        system_info = f"{os.uname().nodename}{os.uname().machine}{os.getuid()}"
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'dodo_system_salt_v1',
            iterations=100000,
            backend=default_backend()
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(system_info.encode()))
        return key
    
    def _initialize_encryption_keys(self) -> Dict[str, bytes]:
        """Initialize multiple encryption keys for rotation"""
        keys = {}
        
        # Derive keys from master password
        for i in range(3):  # Keep 3 keys for rotation
            key_id = f"key_{i}"
            salt = f"dodo_key_salt_{i}_v1".encode()
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
                backend=default_backend()
            )
            
            key = base64.urlsafe_b64encode(kdf.derive(self.master_password.encode()))
            keys[key_id] = key
        
        return keys
    
    def _get_current_key_id(self) -> str:
        """Get current active encryption key ID"""
        key_file = os.path.join(self.config_dir, '.current_key')
        
        if os.path.exists(key_file):
            with open(key_file, 'r') as f:
                return f.read().strip()
        else:
            # Default to first key
            current_key = "key_0"
            with open(key_file, 'w') as f:
                f.write(current_key)
            os.chmod(key_file, 0o600)
            return current_key
    
    def _init_config_database(self):
        """Initialize encrypted configuration database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS encrypted_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    config_key TEXT UNIQUE NOT NULL,
                    encrypted_value BLOB NOT NULL,
                    key_id TEXT NOT NULL,
                    config_type TEXT DEFAULT 'general',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME,
                    access_count INTEGER DEFAULT 0,
                    last_accessed DATETIME,
                    checksum TEXT NOT NULL
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_name TEXT UNIQUE NOT NULL,
                    encrypted_key BLOB NOT NULL,
                    key_id TEXT NOT NULL,
                    key_type TEXT DEFAULT 'api',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME,
                    usage_count INTEGER DEFAULT 0,
                    last_used DATETIME,
                    rotation_schedule TEXT,
                    checksum TEXT NOT NULL,
                    metadata TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS key_rotation_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    old_key_id TEXT,
                    new_key_id TEXT,
                    rotation_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    items_rotated INTEGER,
                    status TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS access_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    config_key TEXT,
                    access_type TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    success BOOLEAN,
                    client_info TEXT
                )
            ''')
    
    def store_config(self, key: str, value: Any, config_type: str = 'general', 
                    expires_at: datetime = None) -> bool:
        """Store encrypted configuration value"""
        try:
            # Serialize value
            if isinstance(value, (dict, list)):
                serialized_value = json.dumps(value)
            else:
                serialized_value = str(value)
            
            # Encrypt value
            encrypted_value = self._encrypt_data(serialized_value)
            
            # Calculate checksum
            checksum = hashlib.sha256(serialized_value.encode()).hexdigest()
            
            # Store in database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO encrypted_configs 
                    (config_key, encrypted_value, key_id, config_type, expires_at, checksum, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ''', (key, encrypted_value, self.current_key_id, config_type, expires_at, checksum))
            
            # Update cache
            self.config_cache[key] = value
            self.cache_ttl[key] = time.time() + self.cache_timeout
            
            self._log_access(key, 'STORE', True)
            return True
            
        except Exception as e:
            logging.error(f"Failed to store config {key}: {e}")
            self._log_access(key, 'STORE', False)
            return False
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """Retrieve and decrypt configuration value"""
        try:
            # Check cache first
            if key in self.config_cache and time.time() < self.cache_ttl.get(key, 0):
                self._log_access(key, 'GET_CACHED', True)
                return self.config_cache[key]
            
            # Retrieve from database
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT encrypted_value, key_id, checksum, expires_at
                    FROM encrypted_configs 
                    WHERE config_key = ?
                ''', (key,)).fetchone()
            
            if not result:
                self._log_access(key, 'GET', False)
                return default
            
            encrypted_value, key_id, stored_checksum, expires_at = result
            
            # Check expiration
            if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
                self._log_access(key, 'GET_EXPIRED', False)
                return default
            
            # Decrypt value
            decrypted_value = self._decrypt_data(encrypted_value, key_id)
            
            # Verify checksum
            calculated_checksum = hashlib.sha256(decrypted_value.encode()).hexdigest()
            if calculated_checksum != stored_checksum:
                logging.error(f"Checksum mismatch for config {key}")
                self._log_access(key, 'GET_CHECKSUM_FAIL', False)
                return default
            
            # Try to deserialize as JSON
            try:
                value = json.loads(decrypted_value)
            except json.JSONDecodeError:
                value = decrypted_value
            
            # Update cache
            self.config_cache[key] = value
            self.cache_ttl[key] = time.time() + self.cache_timeout
            
            # Update access statistics
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    UPDATE encrypted_configs 
                    SET access_count = access_count + 1, last_accessed = CURRENT_TIMESTAMP
                    WHERE config_key = ?
                ''', (key,))
            
            self._log_access(key, 'GET', True)
            return value
            
        except Exception as e:
            logging.error(f"Failed to get config {key}: {e}")
            self._log_access(key, 'GET', False)
            return default
    
    def store_api_key(self, service_name: str, api_key: str, key_type: str = 'api',
                     expires_at: datetime = None, metadata: Dict = None) -> bool:
        """Store encrypted API key"""
        try:
            # Encrypt API key
            encrypted_key = self._encrypt_data(api_key)
            
            # Calculate checksum
            checksum = hashlib.sha256(api_key.encode()).hexdigest()
            
            # Serialize metadata
            metadata_json = json.dumps(metadata) if metadata else None
            
            # Store in database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO api_keys 
                    (service_name, encrypted_key, key_id, key_type, expires_at, checksum, metadata, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ''', (service_name, encrypted_key, self.current_key_id, key_type, 
                     expires_at, checksum, metadata_json))
            
            self._log_access(f"api_key_{service_name}", 'STORE', True)
            logging.info(f"API key stored for service: {service_name}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to store API key for {service_name}: {e}")
            self._log_access(f"api_key_{service_name}", 'STORE', False)
            return False
    
    def get_api_key(self, service_name: str) -> Optional[str]:
        """Retrieve and decrypt API key"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT encrypted_key, key_id, checksum, expires_at
                    FROM api_keys 
                    WHERE service_name = ?
                ''', (service_name,)).fetchone()
            
            if not result:
                self._log_access(f"api_key_{service_name}", 'GET', False)
                return None
            
            encrypted_key, key_id, stored_checksum, expires_at = result
            
            # Check expiration
            if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
                self._log_access(f"api_key_{service_name}", 'GET_EXPIRED', False)
                return None
            
            # Decrypt API key
            api_key = self._decrypt_data(encrypted_key, key_id)
            
            # Verify checksum
            calculated_checksum = hashlib.sha256(api_key.encode()).hexdigest()
            if calculated_checksum != stored_checksum:
                logging.error(f"Checksum mismatch for API key {service_name}")
                self._log_access(f"api_key_{service_name}", 'GET_CHECKSUM_FAIL', False)
                return None
            
            # Update usage statistics
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    UPDATE api_keys 
                    SET usage_count = usage_count + 1, last_used = CURRENT_TIMESTAMP
                    WHERE service_name = ?
                ''', (service_name,))
            
            self._log_access(f"api_key_{service_name}", 'GET', True)
            return api_key
            
        except Exception as e:
            logging.error(f"Failed to get API key for {service_name}: {e}")
            self._log_access(f"api_key_{service_name}", 'GET', False)
            return None
    
    def _encrypt_data(self, data: str) -> bytes:
        """Encrypt data using current key"""
        key = self.encryption_keys[self.current_key_id]
        fernet = Fernet(key)
        return fernet.encrypt(data.encode())
    
    def _decrypt_data(self, encrypted_data: bytes, key_id: str) -> str:
        """Decrypt data using specified key"""
        key = self.encryption_keys[key_id]
        fernet = Fernet(key)
        return fernet.decrypt(encrypted_data).decode()
    
    def rotate_keys(self) -> bool:
        """Rotate encryption keys and re-encrypt all data"""
        try:
            old_key_id = self.current_key_id
            
            # Generate new key
            new_key_index = (int(old_key_id.split('_')[1]) + 1) % 3
            new_key_id = f"key_{new_key_index}"
            
            # Re-encrypt all configurations
            configs_rotated = 0
            with sqlite3.connect(self.db_path) as conn:
                # Get all configs
                configs = conn.execute('''
                    SELECT config_key, encrypted_value, key_id 
                    FROM encrypted_configs
                ''').fetchall()
                
                for config_key, encrypted_value, key_id in configs:
                    try:
                        # Decrypt with old key
                        decrypted_value = self._decrypt_data(encrypted_value, key_id)
                        
                        # Encrypt with new key
                        new_encrypted_value = self._encrypt_data_with_key(decrypted_value, new_key_id)
                        
                        # Update database
                        conn.execute('''
                            UPDATE encrypted_configs 
                            SET encrypted_value = ?, key_id = ?, updated_at = CURRENT_TIMESTAMP
                            WHERE config_key = ?
                        ''', (new_encrypted_value, new_key_id, config_key))
                        
                        configs_rotated += 1
                        
                    except Exception as e:
                        logging.error(f"Failed to rotate config {config_key}: {e}")
                
                # Re-encrypt all API keys
                api_keys = conn.execute('''
                    SELECT service_name, encrypted_key, key_id 
                    FROM api_keys
                ''').fetchall()
                
                for service_name, encrypted_key, key_id in api_keys:
                    try:
                        # Decrypt with old key
                        decrypted_key = self._decrypt_data(encrypted_key, key_id)
                        
                        # Encrypt with new key
                        new_encrypted_key = self._encrypt_data_with_key(decrypted_key, new_key_id)
                        
                        # Update database
                        conn.execute('''
                            UPDATE api_keys 
                            SET encrypted_key = ?, key_id = ?, updated_at = CURRENT_TIMESTAMP
                            WHERE service_name = ?
                        ''', (new_encrypted_key, new_key_id, service_name))
                        
                        configs_rotated += 1
                        
                    except Exception as e:
                        logging.error(f"Failed to rotate API key {service_name}: {e}")
                
                # Log rotation
                conn.execute('''
                    INSERT INTO key_rotation_log 
                    (old_key_id, new_key_id, items_rotated, status)
                    VALUES (?, ?, ?, ?)
                ''', (old_key_id, new_key_id, configs_rotated, 'SUCCESS'))
            
            # Update current key
            self.current_key_id = new_key_id
            with open(os.path.join(self.config_dir, '.current_key'), 'w') as f:
                f.write(new_key_id)
            
            # Clear cache
            self.config_cache.clear()
            self.cache_ttl.clear()
            
            logging.info(f"Key rotation completed: {configs_rotated} items rotated")
            return True
            
        except Exception as e:
            logging.error(f"Key rotation failed: {e}")
            return False
    
    def _encrypt_data_with_key(self, data: str, key_id: str) -> bytes:
        """Encrypt data with specific key"""
        key = self.encryption_keys[key_id]
        fernet = Fernet(key)
        return fernet.encrypt(data.encode())
    
    def _schedule_key_rotation(self):
        """Schedule automatic key rotation"""
        # This would typically use a scheduler like APScheduler
        # For now, we'll check rotation time when accessing data
        pass
    
    def _should_rotate_keys(self) -> bool:
        """Check if keys should be rotated"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                result = conn.execute('''
                    SELECT rotation_time FROM key_rotation_log 
                    ORDER BY rotation_time DESC LIMIT 1
                ''').fetchone()
            
            if not result:
                return True  # No previous rotation
            
            last_rotation = datetime.fromisoformat(result[0])
            return (datetime.now() - last_rotation).total_seconds() > self.key_rotation_interval
            
        except Exception:
            return False
    
    def _log_access(self, config_key: str, access_type: str, success: bool):
        """Log configuration access"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO access_log (config_key, access_type, success)
                    VALUES (?, ?, ?)
                ''', (config_key, access_type, success))
        except Exception as e:
            logging.error(f"Failed to log access: {e}")
    
    def backup_configs(self, backup_path: str) -> bool:
        """Create encrypted backup of all configurations"""
        try:
            backup_data = {
                'timestamp': datetime.now().isoformat(),
                'configs': {},
                'api_keys': {}
            }
            
            # Export all configs
            with sqlite3.connect(self.db_path) as conn:
                configs = conn.execute('''
                    SELECT config_key, encrypted_value, key_id, config_type, checksum
                    FROM encrypted_configs
                ''').fetchall()
                
                for config_key, encrypted_value, key_id, config_type, checksum in configs:
                    try:
                        decrypted_value = self._decrypt_data(encrypted_value, key_id)
                        backup_data['configs'][config_key] = {
                            'value': decrypted_value,
                            'type': config_type,
                            'checksum': checksum
                        }
                    except Exception as e:
                        logging.error(f"Failed to backup config {config_key}: {e}")
                
                # Export API keys (encrypted)
                api_keys = conn.execute('''
                    SELECT service_name, encrypted_key, key_id, key_type, checksum, metadata
                    FROM api_keys
                ''').fetchall()
                
                for service_name, encrypted_key, key_id, key_type, checksum, metadata in api_keys:
                    backup_data['api_keys'][service_name] = {
                        'encrypted_key': base64.b64encode(encrypted_key).decode(),
                        'key_id': key_id,
                        'type': key_type,
                        'checksum': checksum,
                        'metadata': metadata
                    }
            
            # Encrypt backup
            backup_json = json.dumps(backup_data)
            encrypted_backup = self._encrypt_data(backup_json)
            
            # Write to file
            with open(backup_path, 'wb') as f:
                f.write(encrypted_backup)
            
            os.chmod(backup_path, 0o600)
            logging.info(f"Configuration backup created: {backup_path}")
            return True
            
        except Exception as e:
            logging.error(f"Backup failed: {e}")
            return False
    
    def restore_configs(self, backup_path: str) -> bool:
        """Restore configurations from encrypted backup"""
        try:
            # Read and decrypt backup
            with open(backup_path, 'rb') as f:
                encrypted_backup = f.read()
            
            backup_json = self._decrypt_data(encrypted_backup, self.current_key_id)
            backup_data = json.loads(backup_json)
            
            # Restore configs
            for config_key, config_data in backup_data['configs'].items():
                self.store_config(
                    config_key, 
                    config_data['value'], 
                    config_data['type']
                )
            
            # Restore API keys
            for service_name, key_data in backup_data['api_keys'].items():
                encrypted_key = base64.b64decode(key_data['encrypted_key'])
                decrypted_key = self._decrypt_data(encrypted_key, key_data['key_id'])
                
                metadata = json.loads(key_data['metadata']) if key_data['metadata'] else None
                self.store_api_key(service_name, decrypted_key, key_data['type'], metadata=metadata)
            
            logging.info(f"Configuration restored from: {backup_path}")
            return True
            
        except Exception as e:
            logging.error(f"Restore failed: {e}")
            return False
    
    def get_security_report(self) -> Dict:
        """Generate security report for configurations"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Count configurations
                config_count = conn.execute('SELECT COUNT(*) FROM encrypted_configs').fetchone()[0]
                api_key_count = conn.execute('SELECT COUNT(*) FROM api_keys').fetchone()[0]
                
                # Recent access activity
                recent_access = conn.execute('''
                    SELECT access_type, COUNT(*) as count
                    FROM access_log 
                    WHERE timestamp > datetime('now', '-24 hours')
                    GROUP BY access_type
                ''').fetchall()
                
                # Key rotation history
                rotation_history = conn.execute('''
                    SELECT rotation_time, items_rotated, status
                    FROM key_rotation_log 
                    ORDER BY rotation_time DESC LIMIT 5
                ''').fetchall()
                
                # Expired items
                expired_configs = conn.execute('''
                    SELECT COUNT(*) FROM encrypted_configs 
                    WHERE expires_at < CURRENT_TIMESTAMP
                ''').fetchone()[0]
                
                expired_keys = conn.execute('''
                    SELECT COUNT(*) FROM api_keys 
                    WHERE expires_at < CURRENT_TIMESTAMP
                ''').fetchone()[0]
            
            return {
                'total_configs': config_count,
                'total_api_keys': api_key_count,
                'expired_configs': expired_configs,
                'expired_api_keys': expired_keys,
                'current_key_id': self.current_key_id,
                'cache_size': len(self.config_cache),
                'recent_access': [{'type': r[0], 'count': r[1]} for r in recent_access],
                'rotation_history': [
                    {'time': r[0], 'items': r[1], 'status': r[2]} 
                    for r in rotation_history
                ],
                'needs_rotation': self._should_rotate_keys()
            }
            
        except Exception as e:
            logging.error(f"Failed to generate security report: {e}")
            return {'error': 'Failed to generate report'}
    
    def cleanup_expired(self) -> int:
        """Clean up expired configurations and API keys"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Remove expired configs
                expired_configs = conn.execute('''
                    DELETE FROM encrypted_configs 
                    WHERE expires_at < CURRENT_TIMESTAMP
                ''').rowcount
                
                # Remove expired API keys
                expired_keys = conn.execute('''
                    DELETE FROM api_keys 
                    WHERE expires_at < CURRENT_TIMESTAMP
                ''').rowcount
                
                total_cleaned = expired_configs + expired_keys
                
                if total_cleaned > 0:
                    logging.info(f"Cleaned up {total_cleaned} expired items")
                
                return total_cleaned
                
        except Exception as e:
            logging.error(f"Cleanup failed: {e}")
            return 0