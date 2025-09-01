import os
import json
import psutil
import time
import sqlite3
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import threading
import logging

@dataclass
class CommandExecution:
    timestamp: str
    user_input: str
    generated_command: str
    execution_success: bool
    execution_time: float
    model_used: str
    risk_score: float
    output_length: int
    error_message: Optional[str] = None

@dataclass
class SystemMetrics:
    timestamp: str
    cpu_percent: float
    memory_percent: float
    disk_usage: float
    network_io: Dict[str, int]
    process_count: int
    load_average: List[float]

class AnalyticsManager:
    """Comprehensive analytics and monitoring system"""
    
    def __init__(self, config_manager, db_path: str = 'analytics.db'):
        self.config = config_manager
        self.db_path = db_path
        self.analytics_enabled = config_manager.get('logging.analytics_enabled', True)
        self._init_database()
        self._start_monitoring()
    
    def _init_database(self):
        """Initialize SQLite database for analytics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Commands table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                user_input TEXT,
                generated_command TEXT,
                execution_success BOOLEAN,
                execution_time REAL,
                model_used TEXT,
                risk_score REAL,
                output_length INTEGER,
                error_message TEXT
            )
        ''')
        
        # System metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                cpu_percent REAL,
                memory_percent REAL,
                disk_usage REAL,
                network_io TEXT,
                process_count INTEGER,
                load_average TEXT
            )
        ''')
        
        # User sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                start_time TEXT,
                end_time TEXT,
                commands_executed INTEGER,
                errors_occurred INTEGER,
                models_used TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _start_monitoring(self):
        """Start system monitoring in background thread"""
        if self.analytics_enabled:
            monitor_thread = threading.Thread(target=self._monitor_system, daemon=True)
            monitor_thread.start()
    
    def _monitor_system(self):
        """Monitor system metrics continuously"""
        while True:
            try:
                metrics = SystemMetrics(
                    timestamp=datetime.now().isoformat(),
                    cpu_percent=psutil.cpu_percent(interval=1),
                    memory_percent=psutil.virtual_memory().percent,
                    disk_usage=psutil.disk_usage('/').percent,
                    network_io=dict(psutil.net_io_counters()._asdict()),
                    process_count=len(psutil.pids()),
                    load_average=list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0, 0, 0]
                )
                
                self._store_system_metrics(metrics)
                time.sleep(60)  # Monitor every minute
                
            except Exception as e:
                logging.error(f"System monitoring error: {e}")
                time.sleep(60)
    
    def _store_system_metrics(self, metrics: SystemMetrics):
        """Store system metrics in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO system_metrics 
            (timestamp, cpu_percent, memory_percent, disk_usage, network_io, process_count, load_average)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            metrics.timestamp,
            metrics.cpu_percent,
            metrics.memory_percent,
            metrics.disk_usage,
            json.dumps(metrics.network_io),
            metrics.process_count,
            json.dumps(metrics.load_average)
        ))
        
        conn.commit()
        conn.close()
    
    def record_command_execution(self, execution: CommandExecution):
        """Record command execution analytics"""
        if not self.analytics_enabled:
            return
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO commands 
            (timestamp, user_input, generated_command, execution_success, execution_time, 
             model_used, risk_score, output_length, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            execution.timestamp,
            execution.user_input,
            execution.generated_command,
            execution.execution_success,
            execution.execution_time,
            execution.model_used,
            execution.risk_score,
            execution.output_length,
            execution.error_message
        ))
        
        conn.commit()
        conn.close()
    
    def get_usage_statistics(self, days: int = 7) -> Dict[str, Any]:
        """Get comprehensive usage statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Command statistics
        cursor.execute('''
            SELECT 
                COUNT(*) as total_commands,
                SUM(CASE WHEN execution_success THEN 1 ELSE 0 END) as successful_commands,
                AVG(execution_time) as avg_execution_time,
                AVG(risk_score) as avg_risk_score,
                COUNT(DISTINCT model_used) as models_used
            FROM commands 
            WHERE timestamp >= ?
        ''', (start_date.isoformat(),))
        
        command_stats = cursor.fetchone()
        
        # Model usage statistics
        cursor.execute('''
            SELECT model_used, COUNT(*) as usage_count
            FROM commands 
            WHERE timestamp >= ?
            GROUP BY model_used
            ORDER BY usage_count DESC
        ''', (start_date.isoformat(),))
        
        model_usage = dict(cursor.fetchall())
        
        # Error analysis
        cursor.execute('''
            SELECT error_message, COUNT(*) as error_count
            FROM commands 
            WHERE timestamp >= ? AND execution_success = 0 AND error_message IS NOT NULL
            GROUP BY error_message
            ORDER BY error_count DESC
            LIMIT 10
        ''', (start_date.isoformat(),))
        
        common_errors = dict(cursor.fetchall())
        
        # Command patterns
        cursor.execute('''
            SELECT 
                SUBSTR(generated_command, 1, INSTR(generated_command || ' ', ' ') - 1) as command_start,
                COUNT(*) as usage_count
            FROM commands 
            WHERE timestamp >= ?
            GROUP BY command_start
            ORDER BY usage_count DESC
            LIMIT 10
        ''', (start_date.isoformat(),))
        
        command_patterns = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            'period_days': days,
            'total_commands': command_stats[0] or 0,
            'successful_commands': command_stats[1] or 0,
            'success_rate': (command_stats[1] / command_stats[0] * 100) if command_stats[0] > 0 else 0,
            'avg_execution_time': round(command_stats[2] or 0, 3),
            'avg_risk_score': round(command_stats[3] or 0, 3),
            'models_used': command_stats[4] or 0,
            'model_usage': model_usage,
            'common_errors': common_errors,
            'popular_commands': command_patterns
        }
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get current system health metrics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get latest system metrics
        cursor.execute('''
            SELECT * FROM system_metrics 
            ORDER BY timestamp DESC 
            LIMIT 1
        ''')
        
        latest_metrics = cursor.fetchone()
        
        if latest_metrics:
            return {
                'timestamp': latest_metrics[1],
                'cpu_percent': latest_metrics[2],
                'memory_percent': latest_metrics[3],
                'disk_usage': latest_metrics[4],
                'network_io': json.loads(latest_metrics[5]),
                'process_count': latest_metrics[6],
                'load_average': json.loads(latest_metrics[7]),
                'health_score': self._calculate_health_score(latest_metrics)
            }
        
        conn.close()
        return {}
    
    def _calculate_health_score(self, metrics) -> float:
        """Calculate system health score (0-100)"""
        cpu_score = max(0, 100 - metrics[2])  # CPU usage
        memory_score = max(0, 100 - metrics[3])  # Memory usage
        disk_score = max(0, 100 - metrics[4])  # Disk usage
        
        # Weighted average
        health_score = (cpu_score * 0.4 + memory_score * 0.4 + disk_score * 0.2)
        return round(health_score, 2)
    
    def get_performance_trends(self, hours: int = 24) -> Dict[str, List]:
        """Get performance trends over time"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        cursor.execute('''
            SELECT timestamp, cpu_percent, memory_percent, disk_usage
            FROM system_metrics 
            WHERE timestamp >= ?
            ORDER BY timestamp
        ''', (start_time.isoformat(),))
        
        metrics_data = cursor.fetchall()
        conn.close()
        
        return {
            'timestamps': [row[0] for row in metrics_data],
            'cpu_usage': [row[1] for row in metrics_data],
            'memory_usage': [row[2] for row in metrics_data],
            'disk_usage': [row[3] for row in metrics_data]
        }
    
    def generate_analytics_report(self) -> str:
        """Generate comprehensive analytics report"""
        stats = self.get_usage_statistics(30)  # 30 days
        health = self.get_system_health()
        
        report = f"""
DoDo AI Terminal Control - Analytics Report
==========================================
Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

USAGE STATISTICS (Last 30 Days):
- Total Commands Executed: {stats['total_commands']}
- Successful Commands: {stats['successful_commands']}
- Success Rate: {stats['success_rate']:.2f}%
- Average Execution Time: {stats['avg_execution_time']:.3f}s
- Average Risk Score: {stats['avg_risk_score']:.3f}

MODEL USAGE:
"""
        for model, count in stats['model_usage'].items():
            report += f"- {model}: {count} commands\n"
        
        report += f"""
POPULAR COMMANDS:
"""
        for cmd, count in list(stats['popular_commands'].items())[:5]:
            report += f"- {cmd}: {count} uses\n"
        
        if health:
            report += f"""
SYSTEM HEALTH:
- CPU Usage: {health['cpu_percent']:.1f}%
- Memory Usage: {health['memory_percent']:.1f}%
- Disk Usage: {health['disk_usage']:.1f}%
- Health Score: {health['health_score']}/100
- Process Count: {health['process_count']}
"""
        
        return report
    
    def export_data(self, format_type: str = 'json') -> str:
        """Export analytics data in various formats"""
        stats = self.get_usage_statistics(90)  # 3 months
        health = self.get_system_health()
        
        data = {
            'export_timestamp': datetime.now().isoformat(),
            'usage_statistics': stats,
            'system_health': health
        }
        
        if format_type.lower() == 'json':
            return json.dumps(data, indent=2)
        else:
            return str(data)
