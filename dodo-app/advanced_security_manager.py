#!/usr/bin/env python3
"""
Advanced Security Manager for DoDo AI Terminal Control
Ultra-secure implementation with comprehensive threat detection and prevention
"""

import re
import logging
import hashlib
import time
import os
import json
import hmac
import secrets
import subprocess
import psutil
import threading
import sqlite3
import ipaddress
import base64
from typing import List, Dict, Tuple, Optional, Set, Any
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization
from collections import defaultdict, deque
import bcrypt

class AdvancedSecurityManager:
    """Ultra-secure management system for DoDo AI Terminal Control"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.command_history = deque(maxlen=10000)
        self.rate_limits = defaultdict(lambda: {'count': 0, 'window_start': time.time()})
        self.blocked_patterns = self._load_dangerous_patterns()
        self.session_start = datetime.now()
        self.session_id = self._generate_session_id()
        
        # Advanced security features
        self.threat_scores = defaultdict(float)
        self.ip_reputation = {}
        self.failed_attempts = defaultdict(int)
        self.active_sessions = {}
        self.command_whitelist = self._load_command_whitelist()
        self.user_permissions = {}
        self.security_events = deque(maxlen=50000)
        self.honeypots = self._create_honeypots()
        self.intrusion_detection = True
        
        # Encryption and keys
        self.master_key = self._get_or_create_master_key()
        self.session_keys = {}
        self.api_key_encryption = Fernet(self.master_key)
        
        # Monitoring and alerting
        self.monitoring_thread = None
        self.alert_thresholds = self._load_alert_thresholds()
        self.quarantine_list = set()
        self.security_policies = self._load_security_policies()
        
        # Database for forensics
        self._init_security_database()
        
        # Start security monitoring
        self._start_security_monitoring()
        
        logging.info(f"Advanced Security Manager initialized - Session: {self.session_id}")
    
    def _generate_session_id(self) -> str:
        """Generate cryptographically secure session ID"""
        return secrets.token_urlsafe(32)
    
    def _get_or_create_master_key(self) -> bytes:
        """Get or create master encryption key"""
        key_file = os.path.join(os.path.dirname(__file__), '.security_key')
        
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            os.chmod(key_file, 0o600)  # Restrict permissions
            return key
    
    def _load_dangerous_patterns(self) -> List[str]:
        """Load comprehensive dangerous command patterns"""
        patterns = [
            # Destructive file operations
            r'^rm\s+-rf\s+/',
            r'^sudo\s+rm\s+-rf',
            r'^mkfs\.',
            r'^dd\s+if=.*of=/dev/',
            r'^\>\s*/dev/',
            r'^chmod\s+777\s+/',
            r'^chown\s+-R.*/',
            r'^shred\s+',
            r'^wipe\s+',
            r'^srm\s+',
            
            # Process manipulation
            r'^killall\s+-9',
            r'^pkill\s+-9',
            r'^kill\s+-9\s+1',  # Kill init
            r'^:(){ :|:\& };:',  # Fork bomb
            r'^while\s+true.*do.*done',  # Infinite loops
            r'^yes\s+.*\|\s*.*',  # Resource exhaustion
            
            # Network attacks
            r'^curl.*\|\s*sh',
            r'^wget.*\|\s*sh',
            r'^nc\s+-l.*-e',  # Netcat backdoor
            r'^socat.*exec',
            r'^ssh.*-R.*:.*:',  # SSH tunneling
            r'^nmap\s+',
            r'^masscan\s+',
            
            # System modification
            r'^\>\s*/etc/',
            r'^\>\s*/boot/',
            r'^\>\s*/usr/bin/',
            r'^\>\s*/bin/',
            r'^echo.*\>\s*/etc/passwd',
            r'^usermod\s+-a\s+-G\s+sudo',
            r'^passwd\s+root',
            
            # Windows specific
            r'^format\s+c:',
            r'^deltree\s+/',
            r'^rd\s+/s\s+/q',
            r'^reg\s+delete',
            r'^net\s+user.*\s+/add',
            r'^powershell.*-encodedcommand',
            
            # Database attacks
            r'DROP\s+TABLE',
            r'DELETE\s+FROM.*WHERE\s+1=1',
            r'TRUNCATE\s+TABLE',
            r'ALTER\s+TABLE.*DROP',
            
            # Code injection
            r'eval\s*\(',
            r'exec\s*\(',
            r'system\s*\(',
            r'__import__\s*\(',
            r'subprocess\.',
            
            # Crypto mining
            r'xmrig',
            r'cpuminer',
            r'ccminer',
            r'ethminer',
            
            # Privilege escalation
            r'^sudo\s+su\s+-',
            r'^su\s+-\s+root',
            r'SUID.*chmod\s+4755',
            r'^sudo\s+-i',
            
            # Data exfiltration
            r'base64.*\|\s*curl',
            r'tar.*\|\s*nc',
            r'zip.*\|\s*curl',
            r'scp.*\*',
            
            # Memory/disk attacks
            r'^cat\s+/dev/zero\s*\>',
            r'^dd\s+if=/dev/zero',
            r'fallocate.*-l.*G',
            
            # Container escapes
            r'docker.*--privileged',
            r'docker.*-v\s*/:/host',
            r'kubectl.*exec.*--',
            
            # Reverse shells
            r'bash\s+-i\s*\>\&',
            r'python.*socket.*exec',
            r'perl.*socket.*exec',
            r'ruby.*socket.*exec'
        ]
        
        # Load custom patterns from config
        custom_patterns = self.config.get('security', {}).get('custom_dangerous_patterns', [])
        patterns.extend(custom_patterns)
        
        return patterns
    
    def _load_command_whitelist(self) -> Set[str]:
        """Load approved command whitelist"""
        default_whitelist = {
            'ls', 'pwd', 'cd', 'cat', 'less', 'more', 'head', 'tail',
            'grep', 'find', 'locate', 'which', 'whereis', 'file',
            'stat', 'du', 'df', 'free', 'uptime', 'whoami', 'id',
            'date', 'cal', 'history', 'alias', 'echo', 'printf',
            'wc', 'sort', 'uniq', 'cut', 'awk', 'sed', 'tr',
            'git', 'npm', 'pip', 'python', 'node', 'java', 'gcc',
            'make', 'cmake', 'docker', 'kubectl', 'helm'
        }
        
        custom_whitelist = set(self.config.get('security', {}).get('command_whitelist', []))
        return default_whitelist.union(custom_whitelist)
    
    def _create_honeypots(self) -> Set[str]:
        """Create honeypot commands to detect attackers"""
        return {
            '/etc/shadow', '/etc/passwd', '/root/.ssh/id_rsa',
            'admin', 'administrator', 'root', 'toor',
            'password', '123456', 'admin123'
        }
    
    def _load_alert_thresholds(self) -> Dict[str, Any]:
        """Load security alert thresholds"""
        return {
            'failed_attempts_threshold': 5,
            'rate_limit_threshold': 100,
            'threat_score_threshold': 75,
            'suspicious_pattern_threshold': 3,
            'resource_usage_threshold': 80,
            'session_duration_threshold': 3600  # 1 hour
        }
    
    def _load_security_policies(self) -> Dict[str, Any]:
        """Load security policies"""
        return {
            'require_2fa': self.config.get('security', {}).get('require_2fa', False),
            'max_session_duration': self.config.get('security', {}).get('max_session_duration', 3600),
            'ip_whitelist': self.config.get('security', {}).get('ip_whitelist', []),
            'geo_restrictions': self.config.get('security', {}).get('geo_restrictions', []),
            'time_restrictions': self.config.get('security', {}).get('time_restrictions', {}),
            'command_logging': self.config.get('security', {}).get('command_logging', True),
            'sandbox_mode': self.config.get('security', {}).get('sandbox_mode', False)
        }
    
    def _init_security_database(self):
        """Initialize security forensics database"""
        self.db_path = os.path.join(os.path.dirname(__file__), 'security.db')
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS security_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    session_id TEXT,
                    event_type TEXT,
                    severity TEXT,
                    source_ip TEXT,
                    user_agent TEXT,
                    command TEXT,
                    threat_score REAL,
                    details TEXT,
                    action_taken TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS failed_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    source_ip TEXT,
                    attempt_type TEXT,
                    details TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE,
                    user_id TEXT,
                    start_time DATETIME,
                    last_activity DATETIME,
                    source_ip TEXT,
                    user_agent TEXT,
                    status TEXT,
                    commands_executed INTEGER DEFAULT 0
                )
            ''')
    
    def _start_security_monitoring(self):
        """Start background security monitoring"""
        if self.monitoring_thread is None or not self.monitoring_thread.is_alive():
            self.monitoring_thread = threading.Thread(
                target=self._security_monitor_loop,
                daemon=True
            )
            self.monitoring_thread.start()
    
    def _security_monitor_loop(self):
        """Background security monitoring loop"""
        while True:
            try:
                self._check_system_resources()
                self._check_suspicious_processes()
                self._cleanup_old_sessions()
                self._update_threat_intelligence()
                self._check_rate_limits()
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logging.error(f"Security monitoring error: {e}")
                time.sleep(60)  # Wait longer on error
    
    def validate_command(self, command: str, context: Dict = None) -> Tuple[bool, str, float]:
        """Comprehensive command validation with threat scoring"""
        if not command or not command.strip():
            return False, "Empty command", 0.0
        
        command = command.strip()
        threat_score = 0.0
        reasons = []
        
        # Check against dangerous patterns
        for pattern in self.blocked_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                threat_score += 50.0
                reasons.append(f"Matches dangerous pattern: {pattern}")
        
        # Check honeypot detection
        for honeypot in self.honeypots:
            if honeypot in command.lower():
                threat_score += 75.0
                reasons.append(f"Honeypot triggered: {honeypot}")
                self._log_security_event("HONEYPOT_TRIGGERED", "HIGH", command, threat_score)
        
        # Command length analysis
        if len(command) > self.config.get('security', {}).get('max_command_length', 1000):
            threat_score += 20.0
            reasons.append("Command too long")
        
        # Suspicious character analysis
        suspicious_chars = ['|', '&', ';', '`', '$', '(', ')', '{', '}']
        suspicious_count = sum(command.count(char) for char in suspicious_chars)
        if suspicious_count > 5:
            threat_score += 15.0
            reasons.append("High suspicious character count")
        
        # Base64 detection
        if re.search(r'[A-Za-z0-9+/]{20,}={0,2}', command):
            threat_score += 30.0
            reasons.append("Potential base64 encoded content")
        
        # URL detection in commands
        if re.search(r'https?://[^\s]+', command):
            threat_score += 25.0
            reasons.append("Contains URLs")
        
        # Check whitelist
        command_parts = command.split()
        if command_parts and command_parts[0] not in self.command_whitelist:
            if not self.config.get('security', {}).get('whitelist_only', False):
                threat_score += 10.0
                reasons.append("Command not in whitelist")
            else:
                threat_score += 100.0
                reasons.append("Command blocked - not in whitelist")
        
        # Context-based analysis
        if context:
            if context.get('repeated_failures', 0) > 3:
                threat_score += 20.0
                reasons.append("Multiple recent failures")
            
            if context.get('rapid_requests', False):
                threat_score += 15.0
                reasons.append("Rapid request pattern")
        
        # Final decision
        threshold = self.alert_thresholds['threat_score_threshold']
        is_safe = threat_score < threshold
        
        # Log the validation
        self._log_command_validation(command, threat_score, is_safe, reasons)
        
        return is_safe, "; ".join(reasons) if reasons else "Safe", threat_score
    
    def check_rate_limit(self, identifier: str, limit: int = None, window: int = 60) -> bool:
        """Advanced rate limiting with adaptive thresholds"""
        if limit is None:
            limit = self.config.get('security', {}).get('rate_limit', 60)
        
        current_time = time.time()
        rate_data = self.rate_limits[identifier]
        
        # Reset window if expired
        if current_time - rate_data['window_start'] > window:
            rate_data['count'] = 0
            rate_data['window_start'] = current_time
        
        rate_data['count'] += 1
        
        # Adaptive rate limiting based on threat score
        user_threat_score = self.threat_scores.get(identifier, 0)
        if user_threat_score > 50:
            limit = max(1, limit // 4)  # Reduce limit for high-threat users
        elif user_threat_score > 25:
            limit = max(5, limit // 2)  # Moderate reduction
        
        if rate_data['count'] > limit:
            self._log_security_event("RATE_LIMIT_EXCEEDED", "MEDIUM", 
                                   f"Identifier: {identifier}, Count: {rate_data['count']}", 
                                   user_threat_score)
            return False
        
        return True
    
    def authenticate_session(self, session_token: str) -> Tuple[bool, Dict]:
        """Authenticate and validate session"""
        try:
            # Decrypt session token
            decrypted_data = self.api_key_encryption.decrypt(session_token.encode())
            session_data = json.loads(decrypted_data.decode())
            
            session_id = session_data.get('session_id')
            timestamp = session_data.get('timestamp')
            
            # Check session expiry
            if time.time() - timestamp > self.security_policies['max_session_duration']:
                return False, {'error': 'Session expired'}
            
            # Validate session exists
            if session_id not in self.active_sessions:
                return False, {'error': 'Invalid session'}
            
            # Update last activity
            self.active_sessions[session_id]['last_activity'] = datetime.now()
            
            return True, self.active_sessions[session_id]
            
        except Exception as e:
            logging.error(f"Session authentication error: {e}")
            return False, {'error': 'Authentication failed'}
    
    def create_secure_session(self, user_id: str, source_ip: str = None) -> str:
        """Create cryptographically secure session"""
        session_id = self._generate_session_id()
        timestamp = time.time()
        
        session_data = {
            'session_id': session_id,
            'user_id': user_id,
            'timestamp': timestamp,
            'source_ip': source_ip
        }
        
        # Encrypt session data
        encrypted_token = self.api_key_encryption.encrypt(
            json.dumps(session_data).encode()
        ).decode()
        
        # Store session
        self.active_sessions[session_id] = {
            'user_id': user_id,
            'start_time': datetime.now(),
            'last_activity': datetime.now(),
            'source_ip': source_ip,
            'commands_executed': 0,
            'threat_score': 0.0
        }
        
        # Log session creation
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO user_sessions 
                (session_id, user_id, start_time, last_activity, source_ip, status)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session_id, user_id, datetime.now(), datetime.now(), source_ip, 'ACTIVE'))
        
        return encrypted_token
    
    def encrypt_api_key(self, api_key: str) -> str:
        """Encrypt API key for secure storage"""
        return self.api_key_encryption.encrypt(api_key.encode()).decode()
    
    def decrypt_api_key(self, encrypted_key: str) -> str:
        """Decrypt API key for use"""
        return self.api_key_encryption.decrypt(encrypted_key.encode()).decode()
    
    def _check_system_resources(self):
        """Monitor system resources for anomalies"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            disk_percent = psutil.disk_usage('/').percent
            
            threshold = self.alert_thresholds['resource_usage_threshold']
            
            if cpu_percent > threshold:
                self._log_security_event("HIGH_CPU_USAGE", "MEDIUM", 
                                       f"CPU: {cpu_percent}%", 25.0)
            
            if memory_percent > threshold:
                self._log_security_event("HIGH_MEMORY_USAGE", "MEDIUM", 
                                       f"Memory: {memory_percent}%", 25.0)
            
            if disk_percent > threshold:
                self._log_security_event("HIGH_DISK_USAGE", "LOW", 
                                       f"Disk: {disk_percent}%", 15.0)
                
        except Exception as e:
            logging.error(f"Resource monitoring error: {e}")
    
    def _check_suspicious_processes(self):
        """Monitor for suspicious processes"""
        suspicious_names = [
            'xmrig', 'cpuminer', 'ccminer', 'ethminer',
            'nc', 'netcat', 'ncat', 'socat',
            'metasploit', 'msfconsole', 'msfvenom'
        ]
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    proc_name = proc.info['name'].lower()
                    if any(sus in proc_name for sus in suspicious_names):
                        self._log_security_event("SUSPICIOUS_PROCESS", "HIGH",
                                               f"Process: {proc.info['name']}, PID: {proc.info['pid']}", 
                                               75.0)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            logging.error(f"Process monitoring error: {e}")
    
    def _cleanup_old_sessions(self):
        """Clean up expired sessions"""
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, session_data in self.active_sessions.items():
            last_activity = session_data['last_activity']
            if (current_time - last_activity).seconds > self.security_policies['max_session_duration']:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.active_sessions[session_id]
            self._log_security_event("SESSION_EXPIRED", "LOW", 
                                   f"Session: {session_id}", 0.0)
    
    def _update_threat_intelligence(self):
        """Update threat intelligence data"""
        # This would typically fetch from external threat intelligence feeds
        # For now, we'll implement basic local threat scoring updates
        pass
    
    def _check_rate_limits(self):
        """Check and clean up rate limit data"""
        current_time = time.time()
        expired_identifiers = []
        
        for identifier, data in self.rate_limits.items():
            if current_time - data['window_start'] > 300:  # 5 minutes
                expired_identifiers.append(identifier)
        
        for identifier in expired_identifiers:
            del self.rate_limits[identifier]
    
    def _log_security_event(self, event_type: str, severity: str, details: str, threat_score: float):
        """Log security event to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO security_events 
                    (session_id, event_type, severity, details, threat_score)
                    VALUES (?, ?, ?, ?, ?)
                ''', (self.session_id, event_type, severity, details, threat_score))
            
            # Add to in-memory events
            event = {
                'timestamp': datetime.now(),
                'session_id': self.session_id,
                'event_type': event_type,
                'severity': severity,
                'details': details,
                'threat_score': threat_score
            }
            self.security_events.append(event)
            
            # Log to file
            logging.warning(f"SECURITY EVENT [{severity}] {event_type}: {details} (Score: {threat_score})")
            
        except Exception as e:
            logging.error(f"Failed to log security event: {e}")
    
    def _log_command_validation(self, command: str, threat_score: float, is_safe: bool, reasons: List[str]):
        """Log command validation results"""
        action = "ALLOWED" if is_safe else "BLOCKED"
        details = f"Command: {command[:100]}..., Reasons: {'; '.join(reasons)}"
        
        self._log_security_event("COMMAND_VALIDATION", 
                               "LOW" if is_safe else "HIGH",
                               details, threat_score)
    
    def get_security_report(self) -> Dict[str, Any]:
        """Generate comprehensive security report"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get recent events
                recent_events = conn.execute('''
                    SELECT event_type, severity, COUNT(*) as count
                    FROM security_events 
                    WHERE timestamp > datetime('now', '-24 hours')
                    GROUP BY event_type, severity
                    ORDER BY count DESC
                ''').fetchall()
                
                # Get threat score distribution
                threat_scores = conn.execute('''
                    SELECT AVG(threat_score) as avg_score, MAX(threat_score) as max_score
                    FROM security_events 
                    WHERE timestamp > datetime('now', '-24 hours')
                ''').fetchone()
            
            return {
                'session_id': self.session_id,
                'active_sessions': len(self.active_sessions),
                'recent_events': [{'type': e[0], 'severity': e[1], 'count': e[2]} for e in recent_events],
                'threat_scores': {
                    'average': threat_scores[0] or 0.0,
                    'maximum': threat_scores[1] or 0.0
                },
                'rate_limits': len(self.rate_limits),
                'quarantined_items': len(self.quarantine_list),
                'security_policies': self.security_policies,
                'system_status': 'SECURE' if (threat_scores[1] or 0) < 50 else 'ELEVATED'
            }
            
        except Exception as e:
            logging.error(f"Failed to generate security report: {e}")
            return {'error': 'Failed to generate report'}
    
    def quarantine_command(self, command: str, reason: str):
        """Quarantine suspicious command"""
        quarantine_item = {
            'command': command,
            'reason': reason,
            'timestamp': datetime.now(),
            'session_id': self.session_id
        }
        
        self.quarantine_list.add(json.dumps(quarantine_item, default=str))
        self._log_security_event("COMMAND_QUARANTINED", "HIGH", 
                               f"Command: {command}, Reason: {reason}", 100.0)
    
    def emergency_shutdown(self, reason: str):
        """Emergency security shutdown"""
        logging.critical(f"EMERGENCY SHUTDOWN: {reason}")
        
        # Log emergency event
        self._log_security_event("EMERGENCY_SHUTDOWN", "CRITICAL", reason, 100.0)
        
        # Clear all active sessions
        self.active_sessions.clear()
        
        # Stop monitoring
        if self.monitoring_thread:
            self.monitoring_thread = None
        
        # Additional emergency measures could be implemented here
        # such as notifying administrators, creating forensic snapshots, etc.