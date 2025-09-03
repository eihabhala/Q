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
from typing import List, Dict, Tuple, Optional, Set, Any
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization
import base64
import ipaddress
from collections import defaultdict, deque
import sqlite3

class SecurityManager:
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
        self.command_whitelist = set()
        self.user_permissions = {}
        self.security_events = deque(maxlen=50000)
        self.honeypots = set()
        self.intrusion_detection = True
        
        # Encryption and keys
        self.master_key = self._get_or_create_master_key()
        self.session_keys = {}
        self.api_key_encryption = Fernet(self.master_key)
        
        # Monitoring and alerting
        self.monitoring_thread = None
        self.alert_thresholds = self._load_alert_thresholds()
        self.quarantine_list = set()
        
        # Database for forensics
        self._init_security_database()
        
        # Start security monitoring
        self._start_security_monitoring()
        
    def _load_dangerous_patterns(self) -> List[str]:
        """Load dangerous command patterns"""
        default_patterns = [
            r'^rm\s+-rf\s+/',
            r'^sudo\s+rm\s+-rf',
            r'^mkfs\.',
            r'^dd\s+if=.*of=/dev/',
            r'^>\s*/dev/',
            r'^chmod\s+777\s+/',
            r'^chown\s+-R.*/',
            r'^killall\s+-9',
            r'^:(){ :|:& };:',  # Fork bomb
            r'^curl.*\|\s*sh',
            r'^wget.*\|\s*sh',
            r'^format\s+c:',  # Windows format
            r'^deltree\s+/',
            r'^rd\s+/s\s+/q',
            r'>\s*/etc/',
            r'>\s*/boot/',
            r'>\s*/usr/bin/',
            r'>\s*/bin/'
        ]
        
        custom_patterns = self.config.get('security.dangerous_patterns', [])
        return default_patterns + custom_patterns
    
    def validate_command(self, command: str, user_input: str) -> Tuple[bool, str]:
        """Validate if a command is safe to execute"""
        
        # Check if dangerous commands are enabled
        if not self.config.get('security.dangerous_commands_enabled', False):
            # Check against dangerous patterns
            for pattern in self.blocked_patterns:
                if re.search(pattern, command, re.IGNORECASE):
                    return False, f"Command blocked: Matches dangerous pattern '{pattern}'"
        
        # Check command length
        max_length = self.config.get('security.max_command_length', 1000)
        if len(command) > max_length:
            return False, f"Command too long: {len(command)} > {max_length} characters"
        
        # Rate limiting check
        if not self._check_rate_limit():
            return False, "Rate limit exceeded. Please wait before executing more commands."
        
        # Log the validation
        self._log_command_validation(command, user_input, True)
        
        return True, "Command validated successfully"
    
    def _check_rate_limit(self) -> bool:
        """Check if rate limit is exceeded"""
        current_time = time.time()
        rate_limit = self.config.get('performance.rate_limit', 100)
        
        # Clean old entries (older than 1 hour)
        self.rate_limits = {
            timestamp: count for timestamp, count in self.rate_limits.items()
            if current_time - timestamp < 3600
        }
        
        # Count recent commands
        recent_commands = sum(
            count for timestamp, count in self.rate_limits.items()
            if current_time - timestamp < 3600
        )
        
        if recent_commands >= rate_limit:
            return False
        
        # Add current command
        minute_key = int(current_time // 60) * 60
        self.rate_limits[minute_key] = self.rate_limits.get(minute_key, 0) + 1
        
        return True
    
    def _log_command_validation(self, command: str, user_input: str, is_safe: bool):
        """Log command validation for security audit"""
        timestamp = datetime.now().isoformat()
        status = "SAFE" if is_safe else "BLOCKED"
        
        log_entry = {
            'timestamp': timestamp,
            'user_input': user_input,
            'generated_command': command,
            'status': status,
            'session_duration': str(datetime.now() - self.session_start)
        }
        
        # Log to security file
        security_log = self.config.get('logging.security_log', 'security.log')
        logging.basicConfig(filename=security_log, level=logging.INFO)
        logging.info(f"SECURITY_VALIDATION: {log_entry}")
    
    def get_security_stats(self) -> Dict:
        """Get security statistics"""
        total_commands = len(self.command_history)
        blocked_commands = sum(1 for cmd in self.command_history if not cmd.get('is_safe', True))
        
        return {
            'total_commands': total_commands,
            'blocked_commands': blocked_commands,
            'success_rate': (total_commands - blocked_commands) / total_commands if total_commands > 0 else 0,
            'session_duration': str(datetime.now() - self.session_start),
            'rate_limit_status': self._get_rate_limit_status()
        }
    
    def _get_rate_limit_status(self) -> Dict:
        """Get current rate limit status"""
        current_time = time.time()
        recent_commands = sum(
            count for timestamp, count in self.rate_limits.items()
            if current_time - timestamp < 3600
        )
        
        rate_limit = self.config.get('performance.rate_limit', 100)
        
        return {
            'commands_in_last_hour': recent_commands,
            'rate_limit': rate_limit,
            'remaining': max(0, rate_limit - recent_commands),
            'percentage_used': (recent_commands / rate_limit) * 100 if rate_limit > 0 else 0
        }
    
    def add_custom_pattern(self, pattern: str) -> bool:
        """Add a custom dangerous pattern"""
        try:
            re.compile(pattern)  # Validate regex
            if pattern not in self.blocked_patterns:
                self.blocked_patterns.append(pattern)
                return True
        except re.error:
            return False
        return False
    
    def remove_custom_pattern(self, pattern: str) -> bool:
        """Remove a custom dangerous pattern"""
        try:
            self.blocked_patterns.remove(pattern)
            return True
        except ValueError:
            return False
    
    def get_command_risk_score(self, command: str) -> float:
        """Calculate risk score for a command (0.0 = safe, 1.0 = very dangerous)"""
        risk_score = 0.0
        
        # Check against dangerous patterns
        for pattern in self.blocked_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                risk_score += 0.8
        
        # Check for privilege escalation
        if re.search(r'\bsudo\b', command, re.IGNORECASE):
            risk_score += 0.3
        
        # Check for file system operations
        fs_patterns = [r'\brm\b', r'\bmv\b', r'\bcp\b', r'\bchmod\b', r'\bchown\b']
        for pattern in fs_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                risk_score += 0.2
        
        # Check for network operations
        if re.search(r'\b(curl|wget|ssh|scp|nc|netcat)\b', command, re.IGNORECASE):
            risk_score += 0.1
        
        # Check for system operations
        if re.search(r'\b(systemctl|service|mount|umount|fdisk)\b', command, re.IGNORECASE):
            risk_score += 0.2
        
        return min(1.0, risk_score)
