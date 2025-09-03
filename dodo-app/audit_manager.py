#!/usr/bin/env python3
"""
Advanced Audit Logging and Forensic Capabilities
Comprehensive logging, monitoring, and forensic analysis for DoDo AI Terminal Control
"""

import os
import json
import time
import hashlib
import sqlite3
import logging
import threading
import gzip
import shutil
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization
import psutil
import socket

class AuditManager:
    """Comprehensive audit logging and forensic analysis system"""
    
    def __init__(self, config_manager, security_manager):
        self.config = config_manager
        self.security = security_manager
        self.audit_dir = os.path.join(os.path.dirname(__file__), '.audit')
        self.db_path = os.path.join(self.audit_dir, 'audit.db')
        self.log_rotation_size = 100 * 1024 * 1024  # 100MB
        self.retention_days = 365
        
        # Create audit directory
        os.makedirs(self.audit_dir, mode=0o700, exist_ok=True)
        
        # Initialize database
        self._init_audit_database()
        
        # Digital signatures for log integrity
        self.signing_key = self._get_or_create_signing_key()
        
        # Real-time monitoring
        self.monitoring_active = True
        self.monitoring_thread = None
        self._start_monitoring()
        
        logging.info("Audit Manager initialized")
    
    def _init_audit_database(self):
        """Initialize audit database with comprehensive tables"""
        with sqlite3.connect(self.db_path) as conn:
            # Main audit log
            conn.execute('''
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    user_id TEXT,
                    session_id TEXT,
                    source_ip TEXT,
                    user_agent TEXT,
                    command TEXT,
                    parameters TEXT,
                    result TEXT,
                    execution_time REAL,
                    resource_usage TEXT,
                    threat_score REAL,
                    signature TEXT,
                    checksum TEXT NOT NULL
                )
            ''')
            
            # System events
            conn.execute('''
                CREATE TABLE IF NOT EXISTS system_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    event_type TEXT NOT NULL,
                    process_id INTEGER,
                    process_name TEXT,
                    cpu_usage REAL,
                    memory_usage INTEGER,
                    network_connections TEXT,
                    file_operations TEXT,
                    system_calls TEXT,
                    signature TEXT
                )
            ''')
            
            # Security incidents
            conn.execute('''
                CREATE TABLE IF NOT EXISTS security_incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    incident_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    source_ip TEXT,
                    user_id TEXT,
                    session_id TEXT,
                    attack_vector TEXT,
                    payload TEXT,
                    response_action TEXT,
                    investigation_status TEXT DEFAULT 'OPEN',
                    analyst_notes TEXT,
                    signature TEXT
                )
            ''')
            
            # File integrity monitoring
            conn.execute('''
                CREATE TABLE IF NOT EXISTS file_integrity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    file_path TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    old_hash TEXT,
                    new_hash TEXT,
                    file_size INTEGER,
                    permissions TEXT,
                    owner TEXT,
                    process_id INTEGER,
                    signature TEXT
                )
            ''')
            
            # Network activity
            conn.execute('''
                CREATE TABLE IF NOT EXISTS network_activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    connection_type TEXT NOT NULL,
                    local_address TEXT,
                    remote_address TEXT,
                    local_port INTEGER,
                    remote_port INTEGER,
                    protocol TEXT,
                    data_sent INTEGER,
                    data_received INTEGER,
                    process_id INTEGER,
                    signature TEXT
                )
            ''')
            
            # Performance metrics
            conn.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metric_type TEXT NOT NULL,
                    metric_value REAL,
                    threshold_value REAL,
                    alert_triggered BOOLEAN DEFAULT 0,
                    additional_data TEXT
                )
            ''')
            
            # Create indexes for performance
            indexes = [
                'CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp)',
                'CREATE INDEX IF NOT EXISTS idx_audit_event_type ON audit_log(event_type)',
                'CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id)',
                'CREATE INDEX IF NOT EXISTS idx_security_timestamp ON security_incidents(timestamp)',
                'CREATE INDEX IF NOT EXISTS idx_security_severity ON security_incidents(severity)',
                'CREATE INDEX IF NOT EXISTS idx_file_path ON file_integrity(file_path)',
                'CREATE INDEX IF NOT EXISTS idx_network_timestamp ON network_activity(timestamp)'
            ]
            
            for index_sql in indexes:
                conn.execute(index_sql)
    
    def _get_or_create_signing_key(self):
        """Get or create RSA key for log signing"""
        key_file = os.path.join(self.audit_dir, '.signing_key.pem')
        
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                private_key = serialization.load_pem_private_key(
                    f.read(),
                    password=None
                )
        else:
            # Generate new key
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )
            
            # Save private key
            pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
            
            with open(key_file, 'wb') as f:
                f.write(pem)
            os.chmod(key_file, 0o600)
            
            # Save public key
            public_key = private_key.public_key()
            public_pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            
            with open(os.path.join(self.audit_dir, 'signing_key_public.pem'), 'wb') as f:
                f.write(public_pem)
        
        return private_key
    
    def log_event(self, event_type: str, severity: str, details: Dict = None, 
                  user_id: str = None, session_id: str = None) -> bool:
        """Log audit event with digital signature"""
        try:
            timestamp = datetime.now()
            
            # Prepare event data
            event_data = {
                'timestamp': timestamp.isoformat(),
                'event_type': event_type,
                'severity': severity,
                'user_id': user_id,
                'session_id': session_id,
                'source_ip': details.get('source_ip') if details else None,
                'user_agent': details.get('user_agent') if details else None,
                'command': details.get('command') if details else None,
                'parameters': json.dumps(details.get('parameters', {})),
                'result': details.get('result') if details else None,
                'execution_time': details.get('execution_time') if details else None,
                'resource_usage': json.dumps(details.get('resource_usage', {})),
                'threat_score': details.get('threat_score', 0.0)
            }
            
            # Calculate checksum
            event_json = json.dumps(event_data, sort_keys=True)
            checksum = hashlib.sha256(event_json.encode()).hexdigest()
            
            # Create digital signature
            signature = self._sign_data(event_json)
            
            # Store in database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO audit_log 
                    (timestamp, event_type, severity, user_id, session_id, source_ip, 
                     user_agent, command, parameters, result, execution_time, 
                     resource_usage, threat_score, signature, checksum)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    timestamp, event_type, severity, user_id, session_id,
                    event_data['source_ip'], event_data['user_agent'],
                    event_data['command'], event_data['parameters'],
                    event_data['result'], event_data['execution_time'],
                    event_data['resource_usage'], event_data['threat_score'],
                    signature, checksum
                ))
            
            # Write to log file for backup
            self._write_to_log_file(event_data, signature, checksum)
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to log audit event: {e}")
            return False
    
    def log_security_incident(self, incident_type: str, severity: str, 
                            details: Dict = None) -> str:
        """Log security incident and return incident ID"""
        try:
            timestamp = datetime.now()
            incident_id = f"INC_{int(timestamp.timestamp())}_{os.getpid()}"
            
            # Prepare incident data
            incident_data = {
                'timestamp': timestamp.isoformat(),
                'incident_id': incident_id,
                'incident_type': incident_type,
                'severity': severity,
                'source_ip': details.get('source_ip') if details else None,
                'user_id': details.get('user_id') if details else None,
                'session_id': details.get('session_id') if details else None,
                'attack_vector': details.get('attack_vector') if details else None,
                'payload': details.get('payload') if details else None,
                'response_action': details.get('response_action', 'LOGGED')
            }
            
            # Create signature
            incident_json = json.dumps(incident_data, sort_keys=True)
            signature = self._sign_data(incident_json)
            
            # Store in database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO security_incidents 
                    (timestamp, incident_type, severity, source_ip, user_id, session_id,
                     attack_vector, payload, response_action, signature)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    timestamp, incident_type, severity,
                    incident_data['source_ip'], incident_data['user_id'],
                    incident_data['session_id'], incident_data['attack_vector'],
                    incident_data['payload'], incident_data['response_action'],
                    signature
                ))
            
            # Alert if high severity
            if severity in ['HIGH', 'CRITICAL']:
                self._send_security_alert(incident_data)
            
            logging.warning(f"Security incident logged: {incident_id} - {incident_type}")
            return incident_id
            
        except Exception as e:
            logging.error(f"Failed to log security incident: {e}")
            return None
    
    def monitor_file_integrity(self, file_paths: List[str]):
        """Monitor file integrity for specified paths"""
        for file_path in file_paths:
            try:
                if os.path.exists(file_path):
                    stat_info = os.stat(file_path)
                    
                    # Calculate file hash
                    with open(file_path, 'rb') as f:
                        file_hash = hashlib.sha256(f.read()).hexdigest()
                    
                    # Check if file changed
                    with sqlite3.connect(self.db_path) as conn:
                        last_record = conn.execute('''
                            SELECT new_hash FROM file_integrity 
                            WHERE file_path = ? 
                            ORDER BY timestamp DESC LIMIT 1
                        ''', (file_path,)).fetchone()
                        
                        if not last_record or last_record[0] != file_hash:
                            # File changed or new file
                            old_hash = last_record[0] if last_record else None
                            
                            # Log file change
                            signature = self._sign_data(f"{file_path}:{file_hash}:{stat_info.st_mtime}")
                            
                            conn.execute('''
                                INSERT INTO file_integrity 
                                (file_path, operation, old_hash, new_hash, file_size, 
                                 permissions, owner, signature)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (
                                file_path, 'MODIFIED' if old_hash else 'CREATED',
                                old_hash, file_hash, stat_info.st_size,
                                oct(stat_info.st_mode), stat_info.st_uid, signature
                            ))
                            
                            if old_hash:  # File was modified
                                self.log_security_incident(
                                    'FILE_MODIFICATION',
                                    'MEDIUM',
                                    {
                                        'file_path': file_path,
                                        'old_hash': old_hash,
                                        'new_hash': file_hash
                                    }
                                )
                                
            except Exception as e:
                logging.error(f"File integrity monitoring failed for {file_path}: {e}")
    
    def monitor_network_activity(self):
        """Monitor network connections and activity"""
        try:
            connections = psutil.net_connections(kind='inet')
            
            for conn in connections:
                if conn.status == psutil.CONN_ESTABLISHED:
                    # Log active connection
                    signature = self._sign_data(f"{conn.laddr}:{conn.raddr}:{conn.pid}")
                    
                    with sqlite3.connect(self.db_path) as conn_db:
                        conn_db.execute('''
                            INSERT INTO network_activity 
                            (connection_type, local_address, remote_address, 
                             local_port, remote_port, protocol, process_id, signature)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            'ESTABLISHED',
                            conn.laddr.ip if conn.laddr else None,
                            conn.raddr.ip if conn.raddr else None,
                            conn.laddr.port if conn.laddr else None,
                            conn.raddr.port if conn.raddr else None,
                            'TCP' if conn.type == socket.SOCK_STREAM else 'UDP',
                            conn.pid,
                            signature
                        ))
                        
        except Exception as e:
            logging.error(f"Network monitoring failed: {e}")
    
    def collect_system_metrics(self):
        """Collect and log system performance metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self._log_metric('CPU_USAGE', cpu_percent, 80.0)
            
            # Memory usage
            memory = psutil.virtual_memory()
            self._log_metric('MEMORY_USAGE', memory.percent, 85.0)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self._log_metric('DISK_USAGE', disk_percent, 90.0)
            
            # Network I/O
            net_io = psutil.net_io_counters()
            self._log_metric('NETWORK_BYTES_SENT', net_io.bytes_sent, None)
            self._log_metric('NETWORK_BYTES_RECV', net_io.bytes_recv, None)
            
            # Process count
            process_count = len(psutil.pids())
            self._log_metric('PROCESS_COUNT', process_count, 500)
            
        except Exception as e:
            logging.error(f"System metrics collection failed: {e}")
    
    def _log_metric(self, metric_type: str, value: float, threshold: float = None):
        """Log performance metric"""
        try:
            alert_triggered = threshold and value > threshold
            
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO performance_metrics 
                    (metric_type, metric_value, threshold_value, alert_triggered)
                    VALUES (?, ?, ?, ?)
                ''', (metric_type, value, threshold, alert_triggered))
            
            if alert_triggered:
                self.log_security_incident(
                    'PERFORMANCE_THRESHOLD_EXCEEDED',
                    'MEDIUM',
                    {
                        'metric_type': metric_type,
                        'value': value,
                        'threshold': threshold
                    }
                )
                
        except Exception as e:
            logging.error(f"Failed to log metric {metric_type}: {e}")
    
    def _sign_data(self, data: str) -> str:
        """Create digital signature for data"""
        try:
            signature = self.signing_key.sign(
                data.encode(),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return signature.hex()
        except Exception as e:
            logging.error(f"Failed to sign data: {e}")
            return ""
    
    def verify_signature(self, data: str, signature: str) -> bool:
        """Verify digital signature"""
        try:
            public_key = self.signing_key.public_key()
            signature_bytes = bytes.fromhex(signature)
            
            public_key.verify(
                signature_bytes,
                data.encode(),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
        except Exception:
            return False
    
    def _write_to_log_file(self, event_data: Dict, signature: str, checksum: str):
        """Write event to log file for backup"""
        try:
            log_file = os.path.join(self.audit_dir, f"audit_{datetime.now().strftime('%Y%m%d')}.log")
            
            log_entry = {
                **event_data,
                'signature': signature,
                'checksum': checksum
            }
            
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
            
            # Check if rotation is needed
            if os.path.getsize(log_file) > self.log_rotation_size:
                self._rotate_log_file(log_file)
                
        except Exception as e:
            logging.error(f"Failed to write to log file: {e}")
    
    def _rotate_log_file(self, log_file: str):
        """Rotate and compress log file"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            rotated_file = f"{log_file}.{timestamp}"
            compressed_file = f"{rotated_file}.gz"
            
            # Rename current log
            shutil.move(log_file, rotated_file)
            
            # Compress rotated log
            with open(rotated_file, 'rb') as f_in:
                with gzip.open(compressed_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            os.remove(rotated_file)
            
            logging.info(f"Log file rotated and compressed: {compressed_file}")
            
        except Exception as e:
            logging.error(f"Log rotation failed: {e}")
    
    def _send_security_alert(self, incident_data: Dict):
        """Send security alert (placeholder for notification system)"""
        # This would integrate with email, Slack, or other notification systems
        logging.critical(f"SECURITY ALERT: {incident_data['incident_type']} - {incident_data['severity']}")
    
    def _start_monitoring(self):
        """Start background monitoring thread"""
        if not self.monitoring_thread or not self.monitoring_thread.is_alive():
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop,
                daemon=True
            )
            self.monitoring_thread.start()
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect system metrics every 60 seconds
                self.collect_system_metrics()
                
                # Monitor network activity
                self.monitor_network_activity()
                
                # Monitor critical files
                critical_files = [
                    '/etc/passwd', '/etc/shadow', '/etc/sudoers',
                    os.path.join(os.path.dirname(__file__), 'config.json'),
                    os.path.join(os.path.dirname(__file__), '.env')
                ]
                self.monitor_file_integrity(critical_files)
                
                # Clean up old records
                self._cleanup_old_records()
                
                time.sleep(60)  # Monitor every minute
                
            except Exception as e:
                logging.error(f"Monitoring loop error: {e}")
                time.sleep(60)
    
    def _cleanup_old_records(self):
        """Clean up old audit records based on retention policy"""
        try:
            cutoff_date = datetime.now() - timedelta(days=self.retention_days)
            
            with sqlite3.connect(self.db_path) as conn:
                # Clean up old audit logs
                deleted_audit = conn.execute('''
                    DELETE FROM audit_log WHERE timestamp < ?
                ''', (cutoff_date,)).rowcount
                
                # Clean up old system events
                deleted_system = conn.execute('''
                    DELETE FROM system_events WHERE timestamp < ?
                ''', (cutoff_date,)).rowcount
                
                # Clean up old performance metrics
                deleted_metrics = conn.execute('''
                    DELETE FROM performance_metrics WHERE timestamp < ?
                ''', (cutoff_date,)).rowcount
                
                if deleted_audit + deleted_system + deleted_metrics > 0:
                    logging.info(f"Cleaned up old records: {deleted_audit + deleted_system + deleted_metrics}")
                    
        except Exception as e:
            logging.error(f"Cleanup failed: {e}")
    
    def generate_forensic_report(self, start_time: datetime, end_time: datetime, 
                               incident_id: str = None) -> Dict:
        """Generate comprehensive forensic report"""
        try:
            report = {
                'report_id': f"RPT_{int(time.time())}",
                'generated_at': datetime.now().isoformat(),
                'time_range': {
                    'start': start_time.isoformat(),
                    'end': end_time.isoformat()
                },
                'incident_id': incident_id
            }
            
            with sqlite3.connect(self.db_path) as conn:
                # Get audit events
                audit_events = conn.execute('''
                    SELECT * FROM audit_log 
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp
                ''', (start_time, end_time)).fetchall()
                
                # Get security incidents
                security_incidents = conn.execute('''
                    SELECT * FROM security_incidents 
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp
                ''', (start_time, end_time)).fetchall()
                
                # Get file changes
                file_changes = conn.execute('''
                    SELECT * FROM file_integrity 
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp
                ''', (start_time, end_time)).fetchall()
                
                # Get network activity
                network_activity = conn.execute('''
                    SELECT * FROM network_activity 
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp
                ''', (start_time, end_time)).fetchall()
                
                # Get performance metrics
                performance_data = conn.execute('''
                    SELECT * FROM performance_metrics 
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp
                ''', (start_time, end_time)).fetchall()
            
            # Compile report sections
            report['summary'] = {
                'total_events': len(audit_events),
                'security_incidents': len(security_incidents),
                'file_changes': len(file_changes),
                'network_connections': len(network_activity),
                'performance_alerts': len([m for m in performance_data if m[5]])  # alert_triggered
            }
            
            report['events'] = [dict(zip([
                'id', 'timestamp', 'event_type', 'severity', 'user_id', 'session_id',
                'source_ip', 'user_agent', 'command', 'parameters', 'result',
                'execution_time', 'resource_usage', 'threat_score', 'signature', 'checksum'
            ], event)) for event in audit_events]
            
            report['security_incidents'] = [dict(zip([
                'id', 'timestamp', 'incident_type', 'severity', 'source_ip', 'user_id',
                'session_id', 'attack_vector', 'payload', 'response_action',
                'investigation_status', 'analyst_notes', 'signature'
            ], incident)) for incident in security_incidents]
            
            # Add timeline analysis
            report['timeline'] = self._create_timeline_analysis(audit_events, security_incidents)
            
            # Add threat analysis
            report['threat_analysis'] = self._analyze_threats(audit_events, security_incidents)
            
            return report
            
        except Exception as e:
            logging.error(f"Forensic report generation failed: {e}")
            return {'error': str(e)}
    
    def _create_timeline_analysis(self, audit_events: List, security_incidents: List) -> List:
        """Create chronological timeline of events"""
        timeline = []
        
        # Combine and sort all events
        all_events = []
        
        for event in audit_events:
            all_events.append({
                'timestamp': event[1],
                'type': 'audit',
                'event_type': event[2],
                'severity': event[3],
                'details': event[8]  # command
            })
        
        for incident in security_incidents:
            all_events.append({
                'timestamp': incident[1],
                'type': 'security_incident',
                'event_type': incident[2],
                'severity': incident[3],
                'details': incident[7]  # attack_vector
            })
        
        # Sort by timestamp
        all_events.sort(key=lambda x: x['timestamp'])
        
        return all_events
    
    def _analyze_threats(self, audit_events: List, security_incidents: List) -> Dict:
        """Analyze threat patterns and indicators"""
        analysis = {
            'threat_score_distribution': {},
            'attack_patterns': {},
            'suspicious_ips': {},
            'command_frequency': {},
            'risk_assessment': 'LOW'
        }
        
        # Analyze threat scores
        threat_scores = [event[13] for event in audit_events if event[13]]
        if threat_scores:
            analysis['threat_score_distribution'] = {
                'min': min(threat_scores),
                'max': max(threat_scores),
                'avg': sum(threat_scores) / len(threat_scores)
            }
            
            if max(threat_scores) > 75:
                analysis['risk_assessment'] = 'HIGH'
            elif max(threat_scores) > 50:
                analysis['risk_assessment'] = 'MEDIUM'
        
        # Analyze attack patterns
        incident_types = [incident[2] for incident in security_incidents]
        for incident_type in set(incident_types):
            analysis['attack_patterns'][incident_type] = incident_types.count(incident_type)
        
        # Analyze suspicious IPs
        source_ips = [event[6] for event in audit_events if event[6]]
        for ip in set(source_ips):
            count = source_ips.count(ip)
            if count > 10:  # Threshold for suspicious activity
                analysis['suspicious_ips'][ip] = count
        
        return analysis
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)